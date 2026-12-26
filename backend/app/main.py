import json
from dotenv import load_dotenv

load_dotenv()
import asyncio
import os
import time
from uuid import uuid4

from contextlib import asynccontextmanager
from collections import defaultdict, deque

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, inspect, text

from .database import Base, engine, get_db, SessionLocal
from .models import User, Ball, Prediction, ChatMessage, Match
from .auth import (
    hash_password,
    verify_password,
    create_token,
    current_user,
    admin_user,
)
from .live import hub
from .services import (
    create_next_ball,
    score_completed_overs,
    get_innings_teams,
    get_current_innings,
)


# --------------------------------------------------
# DATABASE INITIALIZATION AND MIGRATION
# --------------------------------------------------

Base.metadata.create_all(bind=engine)


def migrate_database():
    """
    Safely migrate existing database tables.

    Existing match and ball data is preserved.
    Duplicate delivery sequences are reported instead
    of being silently modified or deleted.
    """

    inspector = inspect(engine)

    # Add batting_first to older match tables.
    match_columns = {
        column["name"]
        for column in inspector.get_columns("matches")
    }

    if "batting_first" not in match_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE matches "
                    "ADD COLUMN batting_first "
                    "VARCHAR(80) NOT NULL DEFAULT 'team1'"
                )
            )

    # Check for duplicate delivery sequence numbers.
    with engine.connect() as connection:
        duplicates = connection.execute(
            text(
                """
                SELECT match_id, seq, COUNT(*) AS duplicate_count
                FROM balls
                GROUP BY match_id, seq
                HAVING COUNT(*) > 1
                ORDER BY match_id, seq
                LIMIT 20
                """
            )
        ).fetchall()

    if duplicates:
        details = "; ".join(
            (
                f"match={row.match_id}, "
                f"seq={row.seq}, "
                f"count={row.duplicate_count}"
            )
            for row in duplicates
        )

        raise RuntimeError(
            "Cannot create unique ball sequence index. "
            "Duplicate deliveries were found. "
            "No existing ball records were deleted or changed. "
            f"Duplicates: {details}"
        )

    # Create the unique index on existing databases.
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS
                uq_ball_match_seq
                ON balls (match_id, seq)
                """
            )
        )


migrate_database()

rate_log = defaultdict(deque)

# --------------------------------------------------
# GEMINI AI CONFIGURATION
# --------------------------------------------------

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_gemini_model = None


def get_gemini_model():
    global _gemini_model

    if _gemini_model is not None:
        return _gemini_model

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    import google.generativeai as genai

    genai.configure(api_key=api_key)
    _gemini_model = genai.GenerativeModel(GEMINI_MODEL)

    return _gemini_model


def generate_gemini_response(prompt, max_tokens=180):
    model = get_gemini_model()

    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0.3,
            "max_output_tokens": max_tokens,
        },
    )

    answer = (response.text or "").strip()

    if not answer:
        raise RuntimeError("Gemini returned an empty response")

    return answer




# --------------------------------------------------
# BATCHED GEMINI AI COMMENTARY
# --------------------------------------------------

commentary_queue = asyncio.Queue()
commentary_worker_task = None


async def enqueue_ai_commentary(match_id, seq, ball_data):
    """Queue commentary without delaying the live delivery."""
    global commentary_worker_task

    await commentary_queue.put((match_id, seq, ball_data))

    if (
        commentary_worker_task is None
        or commentary_worker_task.done()
    ):
        commentary_worker_task = asyncio.create_task(
            commentary_batch_worker()
        )


async def commentary_batch_worker():
    """Generate commentary for up to five deliveries per Gemini call."""

    while True:
        batch = []

        first = await commentary_queue.get()
        batch.append(first)

        # Collect up to five deliveries, waiting at most 12 seconds.
        while len(batch) < 5:
            try:
                item = await asyncio.wait_for(
                    commentary_queue.get(),
                    timeout=12,
                )
                batch.append(item)
            except asyncio.TimeoutError:
                break

        try:
            deliveries = [
                {
                    "match_id": match_id,
                    "seq": seq,
                    "delivery": data,
                }
                for match_id, seq, data in batch
            ]

            prompt = f"""
You are a professional cricket commentator.

Write exactly one short, exciting commentary sentence
for EACH supplied delivery.

STRICT RULES:
- Use only the supplied delivery data.
- Never invent events, statistics or player actions.
- Preserve the exact match_id and sequence number.
- Do not omit any delivery.
- Do not repeat the existing commentary.
- Return valid JSON only, in this exact structure:

{{
  "commentaries": [
    {{
      "match_id": "match-id",
      "seq": 1,
      "commentary": "Commentary sentence."
    }}
  ]
}}

Deliveries:
{json.dumps(deliveries, ensure_ascii=False)}
"""

            response = await asyncio.wait_for(
                asyncio.to_thread(
                    generate_gemini_response,
                    prompt,
                    700,
                ),
                timeout=45,
            )

            response = response.strip()

            if response.startswith("```"):
                response = response.split("\n", 1)[-1]
                response = response.rsplit("```", 1)[0].strip()

            result = json.loads(response)

            commentary_map = {
                (str(item["match_id"]), int(item["seq"])):
                    item["commentary"].strip()
                for item in result.get("commentaries", [])
                if item.get("match_id")
                and item.get("seq") is not None
                and item.get("commentary")
            }

            # Save and broadcast each delivery independently.
            for match_id, seq, ball_data in batch:
                commentary = commentary_map.get(
                    (str(match_id), int(seq))
                )

                if not commentary:
                    print(
                        f"Gemini omitted commentary: "
                        f"match={match_id}, seq={seq}"
                    )
                    continue

                db = SessionLocal()

                try:
                    ball = (
                        db.query(Ball)
                        .filter_by(
                            match_id=match_id,
                            seq=seq,
                        )
                        .first()
                    )

                    if not ball:
                        print(
                            f"Commentary target not found: "
                            f"match={match_id}, seq={seq}"
                        )
                        continue

                    ball.commentary = commentary
                    db.commit()

                    await hub.broadcast(
                        match_id,
                        {
                            "type": "commentary_update",
                            "seq": seq,
                            "commentary": commentary,
                        },
                    )

                    print(
                        f"Gemini commentary saved: "
                        f"match={match_id}, seq={seq}"
                    )

                except Exception:
                    db.rollback()
                    raise

                finally:
                    db.close()

        except Exception as exc:
            print(
                f"Gemini commentary batch error: "
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            for _ in batch:
                commentary_queue.task_done()

        # Keep API usage below the free-tier request limit.
        await asyncio.sleep(15)


async def moderate_chat_message(message):
    """
    Return True if Gemini considers the message unsafe.
    Fail closed if moderation cannot be completed.
    """
    prompt = f"""
You are a strict cricket community chat moderator.

Determine whether this message contains:
- Harassment or targeted abuse
- Hate speech or discriminatory slurs
- Threats or encouragement of violence
- Sexual harassment
- Encouragement of self-harm
- Severe personal attacks

Ordinary cricket criticism, friendly banter, and disagreement
are allowed.

Message:
{json.dumps(message, ensure_ascii=False)}

Reply with exactly one word:
SAFE
or
UNSAFE
"""

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(
                generate_gemini_response,
                prompt,
                20,
            ),
            timeout=30,
        )

        decision = result.strip().upper()
        decision = decision.strip(" .!`'\"")
        first_word = decision.split()[0] if decision else ""

        if first_word == "UNSAFE":
            return True

        if first_word == "SAFE":
            return False

        raise RuntimeError(
            f"Invalid Gemini moderation response: {result[:100]}"
        )

    except Exception as exc:
        print(f"Gemini moderation error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=503,
            detail="Chat moderation is temporarily unavailable. Please try again.",
        )


def build_match_ai_context(db, match):
    """
    Build factual context exclusively from persisted match data.
    """
    innings = match.current_innings or 1

    score = get_innings_score(db, match.id, innings)

    batting_team, bowling_team = get_innings_team_names(
        match,
        innings,
    )

    rows = get_innings_rows(db, match.id, innings)

    batter_totals = {}

    for ball in rows:
        if ball.batter:
            batter_totals[ball.batter] = (
                batter_totals.get(ball.batter, 0)
                + int(ball.runs or 0)
            )

    top_scorers = sorted(
        batter_totals.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:10]

    recent_deliveries = []

    for ball in rows[-40:]:
        recent_deliveries.append({
            "seq": ball.seq,
            "over": ball.over,
            "ball": ball.ball,
            "batter": ball.batter,
            "bowler": ball.bowler,
            "runs": ball.runs,
            "total_runs": ball.total_runs,
            "wicket": bool(ball.wicket),
            "dismissal_kind": ball.dismissal_kind,
        })

    return {
        "match_id": match.id,
        "format": match.match_format,
        "status": match.status,
        "team1": match.team1,
        "team2": match.team2,
        "innings": innings,
        "batting_team": batting_team,
        "bowling_team": bowling_team,
        "score": score,
        "top_scorers": [
            {"name": name, "runs": runs}
            for name, runs in top_scorers
        ],
        "recent_deliveries": recent_deliveries,
    }


# --------------------------------------------------
# TEAM DIRECTORY
# --------------------------------------------------

INTERNATIONAL_TEAMS = [
    "India", "Australia", "England", "Pakistan",
    "New Zealand", "South Africa", "Sri Lanka",
    "Bangladesh", "Afghanistan", "West Indies",
    "Ireland", "Zimbabwe",
]

IPL_TEAMS = [
    "Chennai Super Kings", "Mumbai Indians",
    "Royal Challengers Bengaluru", "Kolkata Knight Riders",
    "Rajasthan Royals", "Sunrisers Hyderabad",
    "Delhi Capitals", "Punjab Kings",
    "Gujarat Titans", "Lucknow Super Giants",
]

BBL_TEAMS = [
    "Sydney Sixers", "Sydney Thunder",
    "Melbourne Stars", "Melbourne Renegades",
    "Perth Scorchers", "Brisbane Heat",
    "Adelaide Strikers", "Hobart Hurricanes",
]

PSL_TEAMS = [
    "Lahore Qalandars", "Karachi Kings",
    "Islamabad United", "Peshawar Zalmi",
    "Quetta Gladiators", "Multan Sultans",
]


def team_directory():
    return {
        "International": INTERNATIONAL_TEAMS,
        "IPL": IPL_TEAMS,
        "BBL": BBL_TEAMS,
        "PSL": PSL_TEAMS,
    }


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class Signup(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str = Field(min_length=2, max_length=80)


class Login(BaseModel):
    email: EmailStr
    password: str


class PredictionIn(BaseModel):
    innings: int = Field(default=1, ge=1, le=4)
    over: int = Field(ge=0)
    bucket: str


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class MatchStart(BaseModel):
    match_format: str = "T20"
    team1: str = Field(default="India", min_length=2, max_length=80)
    team2: str = Field(default="Australia", min_length=2, max_length=80)
    batting_first: str = "team1"


# --------------------------------------------------
# MATCH HELPERS
# --------------------------------------------------

def get_match_or_404(db, match_id):
    match = db.query(Match).filter_by(id=match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    return match


def get_innings_rows(db, match_id, innings):
    return (
        db.query(Ball)
        .filter(
            Ball.match_id == match_id,
            Ball.innings == innings,
        )
        .order_by(Ball.seq.asc())
        .all()
    )


def get_innings_score(db, match_id, innings):
    rows = get_innings_rows(db, match_id, innings)

    runs = sum(int(ball.total_runs or 0) for ball in rows)
    wickets = sum(1 for ball in rows if bool(ball.wicket))
    legal = sum(1 for ball in rows if bool(ball.legal))

    return {
        "innings": innings,
        "runs": runs,
        "wickets": wickets,
        "legal_balls": legal,
        "overs": f"{legal // 6}.{legal % 6}",
        "run_rate": round(runs / (legal / 6), 2) if legal else 0,
    }


def get_team_order(match):
    if match.batting_first == "team2":
        return match.team2, match.team1

    return match.team1, match.team2


def get_innings_team_names(match, innings):
    first_team, second_team = get_team_order(match)

    if innings in (1, 4):
        return first_team, second_team

    return second_team, first_team


def get_match_innings_count(match):
    return 4 if match.match_format.upper() == "TEST" else 2


def format_dismissal(kind, bowler):
    """
    Convert the stored dismissal kind into scorecard text.
    """
    kind = (kind or "").strip().lower()

    labels = {
        "bowled": "b",
        "caught": "c",
        "lbw": "lbw",
        "run out": "run out",
        "run_out": "run out",
        "stumped": "st",
        "hit wicket": "hit wicket",
        "hit_wicket": "hit wicket",
        "retired hurt": "retired hurt",
        "retired_hurt": "retired hurt",
    }

    if not kind:
        return "out"

    label = labels.get(kind, kind.replace("_", " "))

    if kind == "bowled" and bowler:
        return f"b {bowler}"

    if kind == "lbw" and bowler:
        return f"lbw b {bowler}"

    if kind in ("caught", "stumped") and bowler:
        return f"{label} b {bowler}"

    if kind in ("run out", "run_out"):
        return "run out"

    if kind == "hit wicket" and bowler:
        return f"hit wicket b {bowler}"

    return label


# --------------------------------------------------
# PARTNERSHIP CALCULATION
# --------------------------------------------------

def calculate_partnerships(rows):
    """
    Calculate partnerships in actual batting order.

    - Preserve the first striker as batter1.
    - Preserve the first non-striker as batter2.
    - Strike rotation does not create a new partnership.
    - Include the wicket delivery in the partnership.
    - Count only legal deliveries.
    """
    partnerships = []
    active = None

    def finish_partnership(
        partnership,
        ended_by_wicket=False,
        ball=None,
    ):
        if not partnership:
            return

        partnership["is_current"] = False
        partnership["ended_by_wicket"] = ended_by_wicket

        if ended_by_wicket and ball:
            partnership["wicket"] = {
                "batter": (
                    ball.dismissed_batter
                    or ball.batter
                ),
                "dismissal": format_dismissal(
                    ball.dismissal_kind,
                    ball.bowler,
                ),
                "over": f"{ball.over}.{ball.ball}",
            }
        else:
            partnership["wicket"] = None

        partnerships.append(partnership)

    for ball in rows:
        striker = ball.striker or ball.batter
        non_striker = ball.non_striker

        if not striker:
            continue

        pair = frozenset(
            name
            for name in (striker, non_striker)
            if name
        )

        if active and active["_pair"] != pair:
            finish_partnership(active)
            active = None

        if active is None:
            active = {
                "_pair": pair,
                "batter1": striker,
                "batter2": non_striker or "Unknown",
                "runs": 0,
                "balls": 0,
                "batter1_runs": 0,
                "batter2_runs": 0,
                "is_current": False,
                "ended_by_wicket": False,
                "wicket": None,
            }

        batter_runs = int(ball.runs or 0)
        total_runs = int(ball.total_runs or 0)

        active["runs"] += total_runs

        if bool(ball.legal):
            active["balls"] += 1

        if ball.batter == active["batter1"]:
            active["batter1_runs"] += batter_runs

        elif ball.batter == active["batter2"]:
            active["batter2_runs"] += batter_runs

        if bool(ball.wicket):
            finish_partnership(
                active,
                ended_by_wicket=True,
                ball=ball,
            )
            active = None

    current_partnership = None

    if active:
        active["is_current"] = True
        active["ended_by_wicket"] = False
        active["wicket"] = None

        current_partnership = dict(active)
        partnerships.append(active)

    for partnership in partnerships:
        partnership.pop("_pair", None)

    if current_partnership:
        current_partnership.pop("_pair", None)

    return partnerships, current_partnership


# --------------------------------------------------
# AUTOMATIC MATCH RESULT
# --------------------------------------------------

def get_match_result(db, match):
    if not match or match.status != "COMPLETED":
        return None

    first_team, second_team = get_team_order(match)
    format_name = (match.match_format or "T20").upper()

    def result_data(
        winner=None,
        summary="",
        result_type="",
        margin=None,
    ):
        return {
            "winner": winner,
            "summary": summary,
            "result_type": result_type,
            "margin": margin,
            "is_tie": result_type == "TIE",
            "is_draw": result_type == "DRAW",
        }

    if format_name in ("T20", "ODI"):
        first = get_innings_score(db, match.id, 1)
        second = get_innings_score(db, match.id, 2)

        if not get_innings_rows(db, match.id, 1):
            return None

        if not get_innings_rows(db, match.id, 2):
            return None

        first_runs = first["runs"]
        second_runs = second["runs"]

        if second_runs > first_runs:
            wickets_remaining = max(0, 10 - second["wickets"])
            summary = (
                f"{second_team} won by {wickets_remaining} "
                f"wicket{'s' if wickets_remaining != 1 else ''}"
            )
            return result_data(
                winner=second_team,
                summary=summary,
                result_type="WICKETS",
                margin=wickets_remaining,
            )

        if second_runs == first_runs:
            return result_data(
                summary="Match tied",
                result_type="TIE",
            )

        difference = first_runs - second_runs
        summary = (
            f"{first_team} won by {difference} "
            f"run{'s' if difference != 1 else ''}"
        )

        return result_data(
            winner=first_team,
            summary=summary,
            result_type="RUNS",
            margin=difference,
        )

    if format_name == "TEST":
        innings1 = get_innings_score(db, match.id, 1)
        innings2 = get_innings_score(db, match.id, 2)
        innings3 = get_innings_score(db, match.id, 3)
        innings4 = get_innings_score(db, match.id, 4)

        fourth_rows = get_innings_rows(db, match.id, 4)

        if not fourth_rows:
            return result_data(
                summary="Match drawn",
                result_type="DRAW",
            )

        first_total = innings1["runs"] + innings4["runs"]
        second_total = innings2["runs"] + innings3["runs"]

        target = (
            innings2["runs"]
            + innings3["runs"]
            - innings1["runs"]
            + 1
        )

        fourth_runs = innings4["runs"]
        fourth_wickets = innings4["wickets"]

        if fourth_runs >= target:
            wickets_remaining = max(0, 10 - fourth_wickets)
            summary = (
                f"{first_team} won by {wickets_remaining} "
                f"wicket{'s' if wickets_remaining != 1 else ''}"
            )
            return result_data(
                winner=first_team,
                summary=summary,
                result_type="WICKETS",
                margin=wickets_remaining,
            )

        if first_total == second_total and fourth_wickets >= 10:
            return result_data(
                summary="Test match tied",
                result_type="TIE",
            )

        if fourth_wickets >= 10:
            difference = max(0, second_total - first_total)
            summary = (
                f"{second_team} won by {difference} "
                f"run{'s' if difference != 1 else ''}"
            )
            return result_data(
                winner=second_team,
                summary=summary,
                result_type="RUNS",
                margin=difference,
            )

        return result_data(
            summary="Match drawn",
            result_type="DRAW",
        )

    return None


# --------------------------------------------------
# BALL RESPONSE
# --------------------------------------------------

def ball_payload(ball):
    """
    Normalize either a dictionary returned by create_next_ball()
    or a SQLAlchemy Ball object into the WebSocket/API payload.
    """

    if isinstance(ball, dict):
        payload = dict(ball)
        payload["type"] = "ball"
        return payload

    return {
        "type": "ball",
        "id": ball.id,
        "seq": ball.seq,
        "innings": ball.innings,
        "over": ball.over,
        "ball": ball.ball,
        "batter": ball.batter,
        "striker": ball.striker,
        "non_striker": ball.non_striker,
        "bowler": ball.bowler,
        "runs": ball.runs,
        "total_runs": ball.total_runs,
        "wicket": ball.wicket,
        "legal": ball.legal,
        "dismissed_batter": ball.dismissed_batter,
        "dismissal_kind": ball.dismissal_kind,
        "commentary": ball.commentary,
    }


# --------------------------------------------------
# MULTI-MATCH SIMULATOR
# --------------------------------------------------

async def simulator():
    while True:
        db = SessionLocal()

        try:
            live_matches = (
                db.query(Match)
                .filter_by(status="LIVE")
                .all()
            )

            live_match_ids = [match.id for match in live_matches]

        except Exception as exc:
            print("Simulator query error:", exc)
            live_match_ids = []

        finally:
            db.close()

        for match_id in live_match_ids:
            match_db = SessionLocal()

            try:
                match = (
                    match_db.query(Match)
                    .filter_by(id=match_id)
                    .first()
                )

                if not match or match.status != "LIVE":
                    continue

                ball = create_next_ball(match_db, match_id)

                if ball is None:
                    continue

                score_completed_overs(match_db, match_id)

                payload = ball_payload(ball)

                # Publish the delivery immediately.
                await hub.broadcast(match_id, payload)

                # Generate AI commentary without blocking live delivery.
                await enqueue_ai_commentary(
    match_id,
    payload["seq"],
    payload,
)

            except Exception as exc:
                print(f"Simulator error for {match_id}:", exc)
                match_db.rollback()

            finally:
                match_db.close()

        await asyncio.sleep(3)

# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(simulator())

    try:
        yield
    finally:
        task.cancel()

        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Krikbuzz Live API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173",
    ).split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# HEALTH
# --------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok"}


# --------------------------------------------------
# TEAM DIRECTORY API
# --------------------------------------------------

@app.get("/api/teams")
def get_teams():
    return team_directory()


# --------------------------------------------------
# SIGNUP
# --------------------------------------------------

@app.post("/api/auth/signup")
def signup(body: Signup, db: Session = Depends(get_db)):
    email = body.email.lower()

    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=email,
        name=body.name,
        password_hash=hash_password(body.password),
        role="fan",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "token": create_token(user),
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
        },
    }


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.post("/api/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=body.email.lower()).first()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    return {
        "token": create_token(user),
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
        },
    }


# --------------------------------------------------
# START A NEW MATCH
# --------------------------------------------------

@app.post("/api/matches/start")
def start_match(body: MatchStart, db: Session = Depends(get_db)):
    match_format = body.match_format.upper()
    team1 = body.team1.strip()
    team2 = body.team2.strip()
    batting_first = body.batting_first.lower()

    if match_format not in ["T20", "ODI", "TEST"]:
        raise HTTPException(status_code=422, detail="Format must be T20, ODI or TEST")

    if not team1 or not team2:
        raise HTTPException(status_code=422, detail="Both team names are required")

    if team1.casefold() == team2.casefold():
        raise HTTPException(status_code=422, detail="Please select two different teams")

    if batting_first not in ["team1", "team2"]:
        raise HTTPException(status_code=422, detail="batting_first must be team1 or team2")

    match_id = uuid4().hex[:16]

    match = Match(
        id=match_id,
        team1=team1,
        team2=team2,
        batting_first=batting_first,
        match_format=match_format,
        status="LIVE",
        current_innings=1,
    )

    db.add(match)
    db.commit()
    db.refresh(match)

    first_team, second_team = get_team_order(match)

    return {
        "message": "Match started successfully",
        "match_id": match_id,
        "team1": team1,
        "team2": team2,
        "batting_first": first_team,
        "bowling_first": second_team,
        "format": match_format,
        "status": "LIVE",
    }


# --------------------------------------------------
# MATCH LIST
# --------------------------------------------------

@app.get("/api/matches")
def matches(db: Session = Depends(get_db)):
    all_matches = (
        db.query(Match)
        .order_by(Match.created_at.desc())
        .all()
    )

    output = []

    for match in all_matches:
        innings = match.current_innings or 1

        active_innings = get_current_innings(
            db,
            match.id,
            match.match_format,
        )

        if match.status == "LIVE" and active_innings is None:
            match.status = "COMPLETED"
            db.commit()

        if active_innings is not None:
            innings = active_innings
            match.current_innings = active_innings

        score = get_innings_score(db, match.id, innings)
        batting_team, bowling_team = get_innings_team_names(match, innings)

        innings_scores = []

        for number in range(1, get_match_innings_count(match) + 1):
            has_balls = (
                db.query(Ball.id)
                .filter_by(match_id=match.id, innings=number)
                .first()
            )

            if has_balls:
                innings_data = get_innings_score(db, match.id, number)
                innings_data["batting_team"] = get_innings_team_names(match, number)[0]
                innings_scores.append(innings_data)

        result = get_match_result(db, match)

        output.append({
            "id": match.id,
            "status": match.status,
            "team1": match.team1,
            "team2": match.team2,
            "batting_first": get_team_order(match)[0],
            "format": match.match_format,
            "innings": innings,
            "batting_team": batting_team,
            "bowling_team": bowling_team,
            "runs": score["runs"],
            "wickets": score["wickets"],
            "overs": score["overs"],
            "run_rate": score["run_rate"],
            "innings_scores": innings_scores,
            "result": result,
            "winner": result["winner"] if result else None,
            "result_summary": result["summary"] if result else None,
        })

    return output


# --------------------------------------------------
# BALL-BY-BALL
# --------------------------------------------------

@app.get("/api/matches/{match_id}/balls")
def get_balls(
    match_id: str,
    since: int = 0,
    db: Session = Depends(get_db),
):
    get_match_or_404(db, match_id)

    rows = (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .all()
    )

    return {"balls": [ball_payload(ball) for ball in rows]}


# --------------------------------------------------
# SCORECARD
# --------------------------------------------------

@app.get("/api/matches/{match_id}/scorecard")
def get_scorecard(
    match_id: str,
    innings: int | None = None,
    db: Session = Depends(get_db),
):
    match = get_match_or_404(db, match_id)

    if innings is None:
        innings = match.current_innings or 1

    if innings not in (1, 2, 3, 4):
        raise HTTPException(status_code=422, detail="Innings must be between 1 and 4")

    if innings > get_match_innings_count(match):
        raise HTTPException(
            status_code=422,
            detail="This match format does not have that innings",
        )

    batting_team, _ = get_innings_team_names(match, innings)
    rows = get_innings_rows(db, match_id, innings)

    partnerships, current_partnership = calculate_partnerships(rows)

    squad, _, _, _ = get_innings_teams(
        innings,
        match.team1,
        match.team2,
        match.batting_first,
    )

    if not rows:
        return {
            "match_id": match_id,
            "innings": innings,
            "batting_team": batting_team,
            "score": 0,
            "wickets": 0,
            "overs": "0.0",
            "run_rate": 0,
            "extras": 0,
            "batting": [],
            "bowling": [],
            "fall_of_wickets": [],
            "partnerships": [],
            "current_partnership": None,
        }

    batters = {}

    for player_name in squad:
        batters[player_name] = {
            "name": player_name,
            "runs": 0,
            "balls": 0,
            "fours": 0,
            "sixes": 0,
            "out": False,
            "dismissal": "Did not bat",
        }

    appeared = set()
    bowlers = {}
    fall_of_wickets = []
    over_totals = {}

    total_runs = 0
    total_wickets = 0
    legal_balls = 0
    extras = 0

    for ball in rows:
        ball_runs = int(ball.runs or 0)
        ball_total = int(ball.total_runs or 0)

        total_runs += ball_total
        extras += ball_total - ball_runs

        if bool(ball.legal):
            legal_balls += 1

        if ball.batter:
            appeared.add(ball.batter)

            if ball.batter not in batters:
                batters[ball.batter] = {
                    "name": ball.batter,
                    "runs": 0,
                    "balls": 0,
                    "fours": 0,
                    "sixes": 0,
                    "out": False,
                    "dismissal": "Not out",
                }

            batter = batters[ball.batter]
            batter["runs"] += ball_runs

            if bool(ball.legal):
                batter["balls"] += 1

            if ball_runs == 4:
                batter["fours"] += 1
            elif ball_runs == 6:
                batter["sixes"] += 1

        if ball.non_striker:
            appeared.add(ball.non_striker)

            if ball.non_striker not in batters:
                batters[ball.non_striker] = {
                    "name": ball.non_striker,
                    "runs": 0,
                    "balls": 0,
                    "fours": 0,
                    "sixes": 0,
                    "out": False,
                    "dismissal": "Not out",
                }

        if bool(ball.wicket):
            dismissed = ball.dismissed_batter or ball.batter

            if dismissed:
                appeared.add(dismissed)

                if dismissed not in batters:
                    batters[dismissed] = {
                        "name": dismissed,
                        "runs": 0,
                        "balls": 0,
                        "fours": 0,
                        "sixes": 0,
                        "out": False,
                        "dismissal": "Not out",
                    }

                batters[dismissed]["out"] = True
                batters[dismissed]["dismissal"] = format_dismissal(
                    ball.dismissal_kind,
                    ball.bowler,
                )

        if ball.bowler not in bowlers:
            bowlers[ball.bowler] = {
                "name": ball.bowler,
                "balls": 0,
                "runs": 0,
                "wickets": 0,
                "maidens": 0,
            }

        bowler = bowlers[ball.bowler]
        bowler["runs"] += ball_total

        if bool(ball.legal):
            bowler["balls"] += 1

        if bool(ball.wicket):
            dismissal_kind = (ball.dismissal_kind or "").lower()

            if dismissal_kind not in (
                "run out", "run_out", "retired hurt", "retired_hurt"
            ):
                bowler["wickets"] += 1

        key = (ball.bowler, ball.over)
        over_totals[key] = over_totals.get(key, 0) + ball_total

        if bool(ball.wicket):
            total_wickets += 1
            dismissed = ball.dismissed_batter or ball.batter

            fall_of_wickets.append({
                "wicket": total_wickets,
                "score": total_runs,
                "batter": dismissed,
                "over": f"{ball.over}.{ball.ball}",
                "dismissal": format_dismissal(
                    ball.dismissal_kind,
                    ball.bowler,
                ),
            })

    batting = []

    for player_name in squad:
        if player_name not in appeared:
            continue

        player = batters[player_name]
        balls_faced = player["balls"]

        player["strike_rate"] = (
            round(player["runs"] * 100 / balls_faced, 2)
            if balls_faced else 0
        )

        if not player["out"]:
            player["dismissal"] = "Not out"

        batting.append(player)

    for player_name, player in batters.items():
        if player_name in squad or player_name not in appeared:
            continue

        balls_faced = player["balls"]

        player["strike_rate"] = (
            round(player["runs"] * 100 / balls_faced, 2)
            if balls_faced else 0
        )

        if not player["out"]:
            player["dismissal"] = "Not out"

        batting.append(player)

    for (bowler_name, over), runs in over_totals.items():
        legal_in_over = sum(
            1 for ball in rows
            if ball.bowler == bowler_name
            and ball.over == over
            and bool(ball.legal)
        )

        if legal_in_over == 6 and runs == 0:
            bowlers[bowler_name]["maidens"] += 1

    bowling = []

    for player in bowlers.values():
        balls_bowled = player["balls"]
        player["overs"] = f"{balls_bowled // 6}.{balls_bowled % 6}"

        player["economy"] = (
            round(player["runs"] / (balls_bowled / 6), 2)
            if balls_bowled else 0
        )

        bowling.append(player)

    bowling.sort(key=lambda player: player["wickets"], reverse=True)

    overs = f"{legal_balls // 6}.{legal_balls % 6}"
    run_rate = round(total_runs / (legal_balls / 6), 2) if legal_balls else 0

    return {
        "match_id": match_id,
        "innings": innings,
        "batting_team": batting_team,
        "score": total_runs,
        "wickets": total_wickets,
        "overs": overs,
        "run_rate": run_rate,
        "extras": extras,
        "batting": batting,
        "bowling": bowling,
        "fall_of_wickets": fall_of_wickets,
        "partnerships": partnerships,
        "current_partnership": current_partnership,
    }


# --------------------------------------------------
# WEBSOCKET WITH ORDERED REPLAY
# --------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(
    ws: WebSocket,
    matchId: str = "demo",
    since: int = 0,
):
    """
    Reconnect-safe WebSocket.

    1. Register the socket in replay mode.
    2. Fetch every persisted ball after the client's sequence.
    3. Send historical balls in ascending sequence order.
    4. Flush live events buffered during replay.
    5. Switch to normal live delivery.
    """
    connected = False
    db = SessionLocal()

    try:
        await hub.connect_for_replay(matchId, ws)
        connected = True

        rows = (
            db.query(Ball)
            .filter(
                Ball.match_id == matchId,
                Ball.seq > since,
            )
            .order_by(Ball.seq.asc())
            .all()
        )

        historical_events = [
            ball_payload(ball)
            for ball in rows
        ]

        await hub.finish_replay(
            matchId,
            ws,
            historical_events,
        )

        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        pass

    except Exception as exc:
        print(f"WebSocket error for match {matchId}:", exc)

    finally:
        if connected:
            await hub.disconnect(matchId, ws)

        db.close()


# --------------------------------------------------
# PREDICTIONS
# --------------------------------------------------

@app.post("/api/matches/{match_id}/predictions")
def predict(
    match_id: str,
    body: PredictionIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    match = get_match_or_404(db, match_id)

    if body.innings > get_match_innings_count(match):
        raise HTTPException(
            status_code=422,
            detail="Invalid innings for this match format",
        )

    format_limits = {
        "T20": 20,
        "ODI": 50,
        "TEST": 450,
    }

    max_overs = format_limits.get(match.match_format.upper())

    if max_overs is None:
        raise HTTPException(
            status_code=422,
            detail="Unsupported match format",
        )

    if body.over < 0 or body.over >= max_overs:
        raise HTTPException(
            status_code=422,
            detail=f"Over must be between 0 and {max_overs - 1}",
        )

    if body.bucket not in ["0-5", "6-10", "11+"]:
        raise HTTPException(status_code=422, detail="bucket must be 0-5, 6-10 or 11+")

    legal = (
        db.query(func.count(Ball.id))
        .filter_by(
            match_id=match_id,
            innings=body.innings,
            legal=True,
        )
        .scalar() or 0
    )

    current_over = legal // 6

    if body.over <= current_over:
        raise HTTPException(status_code=409, detail="Predictions lock when the over starts")

    prediction = Prediction(
        user_id=user.id,
        match_id=match_id,
        innings=body.innings,
        over=body.over,
        bucket=body.bucket,
    )

    db.add(prediction)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="You already predicted this over")

    return {
        "status": "saved",
        "prediction": {
            "innings": body.innings,
            "over": body.over,
            "bucket": body.bucket,
        },
    }


# --------------------------------------------------
# LEADERBOARD
# --------------------------------------------------

@app.get("/api/matches/{match_id}/leaderboard")
def leaderboard(match_id: str, db: Session = Depends(get_db)):
    get_match_or_404(db, match_id)

    rows = (
        db.query(
            User.name,
            func.sum(Prediction.points).label("points"),
        )
        .join(Prediction, User.id == Prediction.user_id)
        .filter(Prediction.match_id == match_id)
        .group_by(User.id)
        .order_by(func.sum(Prediction.points).desc())
        .all()
    )

    return {
        "leaderboard": [
            {
                "name": row.name,
                "points": int(row.points or 0),
            }
            for row in rows
        ]
    }


# --------------------------------------------------
# MATCH CHAT
# --------------------------------------------------

@app.post("/api/matches/{match_id}/chat")
async def chat(
    match_id: str,
    body: ChatIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    get_match_or_404(db, match_id)

    # Rate limit is per user and per match.
    now = time.time()
    queue = rate_log[(match_id, user.id)]

    while queue and now - queue[0] > 10:
        queue.popleft()

    if len(queue) >= 5:
        raise HTTPException(
            status_code=429,
            detail="Rate limit: maximum 5 messages per 10 seconds",
        )

    message = body.text.strip()

    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty",
        )

    # Gemini moderation. If moderation is unavailable,
    # the helper returns HTTP 503 rather than allowing the message.
    unsafe = await moderate_chat_message(message)

    if unsafe:
        raise HTTPException(
            status_code=422,
            detail="Message blocked by AI moderation",
        )

    queue.append(now)

    msg = ChatMessage(
        match_id=match_id,
        user_id=user.id,
        user_name=user.name,
        text=message,
    )

    db.add(msg)
    db.commit()
    db.refresh(msg)

    payload = {
        "type": "chat",
        "id": msg.id,
        "name": user.name,
        "text": msg.text,
    }

    await hub.broadcast(match_id, payload)

    return payload

# --------------------------------------------------
# ASK THE MATCH
# --------------------------------------------------

@app.post("/api/matches/{match_id}/ask")
async def ask(
    match_id: str,
    body: AskIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    match = get_match_or_404(db, match_id)

    context = build_match_ai_context(db, match)

    if not context["recent_deliveries"]:
        return {
            "answer": (
                "I don't have enough stored match data "
                "to answer that yet."
            )
        }

    prompt = f"""
You are Krikbuzz Live's cricket match assistant.

Answer the user's question using ONLY the stored match data below.

STRICT RULES:
1. Never invent runs, wickets, players, overs, records or events.
2. Do not use outside cricket knowledge as match statistics.
3. If the stored data does not answer the question, say:
   "I don't have enough stored match data to answer that yet."
4. Be concise, clear and helpful.
5. Distinguish batter runs from team total runs.
6. Do not claim that a match is completed unless its stored status says COMPLETED.

STORED MATCH DATA:
{json.dumps(context, ensure_ascii=False)}

USER QUESTION:
{body.question}

Return only the answer.
"""

    try:
        answer = await asyncio.wait_for(
            asyncio.to_thread(
                generate_gemini_response,
                prompt,
                180,
            ),
            timeout=15,
        )

        return {
            "answer": answer.strip()
        }

    except Exception as exc:
        print("Gemini Ask error:", exc)

        raise HTTPException(
            status_code=503,
            detail="AI match assistant is temporarily unavailable. Please try again.",
        )

# --------------------------------------------------
# ADMIN SIMULATE MATCH
# --------------------------------------------------

@app.post("/api/matches/{match_id}/simulate")
async def simulate(
    match_id: str,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    get_match_or_404(db, match_id)

    ball = create_next_ball(db, match_id)

    if ball is None:
        return {
            "message": "Match is completed or not available."
        }

    score_completed_overs(db, match_id)

    payload = ball_payload(ball)

    await hub.broadcast(match_id, payload)

    await enqueue_ai_commentary(
    match_id,
    payload["seq"],
    payload,
)

    return payload