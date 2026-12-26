
import random

from sqlalchemy.orm import Session
from sqlalchemy import func

from .models import Ball, Prediction, Match


# These are simulated player names, not official team squads.

TEAM_PLAYERS = {
    "India": [
        "R. Sharma", "Y. Jaiswal", "V. Kohli",
        "S. Iyer", "K. Rahul", "H. Pandya",
        "R. Jadeja", "A. Patel", "K. Yadav",
        "J. Bumrah", "M. Siraj",
    ],
    "Australia": [
        "T. Head", "D. Warner", "S. Smith",
        "M. Labuschagne", "G. Maxwell", "J. Inglis",
        "M. Stoinis", "P. Cummins", "M. Starc",
        "A. Zampa", "J. Hazlewood",
    ],
    "England": [
        "J. Root", "B. Stokes", "J. Buttler",
        "H. Brook", "J. Bairstow", "B. Duckett",
        "J. Archer", "M. Wood", "A. Rashid",
        "C. Woakes", "R. Topley",
    ],
    "Pakistan": [
        "B. Azam", "M. Rizwan", "F. Zaman",
        "S. Masood", "I. Ahmed", "S. Khan",
        "S. Afridi", "N. Shah", "H. Rauf",
        "S. Ayub", "M. Wasim",
    ],
    "New Zealand": [
        "K. Williamson", "D. Conway", "T. Latham",
        "D. Mitchell", "G. Phillips", "M. Santner",
        "R. Ravindra", "T. Southee", "T. Boult",
        "L. Ferguson", "M. Henry",
    ],
    "South Africa": [
        "A. Markram", "Q. de Kock", "T. Bavuma",
        "D. Miller", "H. Klaasen", "R. van der Dussen",
        "M. Jansen", "K. Rabada", "A. Nortje",
        "K. Maharaj", "L. Ngidi",
    ],
    "Sri Lanka": [
        "P. Nissanka", "K. Mendis", "A. Mathews",
        "C. Asalanka", "D. Shanaka", "W. Hasaranga",
        "M. Theekshana", "D. Chameera", "L. Kumara",
        "M. Pathirana", "D. Wellalage",
    ],
    "Bangladesh": [
        "L. Das", "T. Iqbal", "N. Shanto",
        "S. Al Hasan", "M. Rahim", "M. Mahmudullah",
        "M. Hossain", "M. Hasan", "T. Ahmed",
        "M. Rahman", "H. Mahmud",
    ],
    "Afghanistan": [
        "R. Gurbaz", "I. Zadran", "R. Shah",
        "H. Shahidi", "M. Nabi", "A. Omarzai",
        "R. Khan", "M. Nabi", "M. Mujeeb",
        "F. Farooqi", "N. Ahmad",
    ],
    "West Indies": [
        "S. Hope", "B. King", "E. Lewis",
        "N. Pooran", "R. Powell", "S. Hetmyer",
        "A. Russell", "J. Holder", "A. Joseph",
        "A. Hosein", "O. Smith",
    ],
    "Ireland": [
        "P. Stirling", "A. Balbirnie", "H. Tector",
        "L. Tucker", "G. Dockrell", "C. Campher",
        "M. Adair", "J. Little", "B. McCarthy",
        "A. McBrine", "C. Young",
    ],
    "Zimbabwe": [
        "C. Ervine", "S. Raza", "S. Williams",
        "C. Madande", "W. Madhevere", "R. Burl",
        "B. Muzarabani", "R. Ngarava", "T. Chatara",
        "W. Masakadza", "B. Bennett",
    ],

    # IPL franchise examples
    "Chennai Super Kings": [
        "R. Gaikwad", "D. Conway", "S. Dube",
        "R. Jadeja", "M. Dhoni", "S. Rizvi",
        "D. Chahar", "M. Pathirana", "T. Deshpande",
        "M. Ali", "S. Thakur",
    ],
    "Mumbai Indians": [
        "R. Sharma", "I. Kishan", "S. Yadav",
        "H. Pandya", "T. Varma", "T. David",
        "J. Bumrah", "P. Chawla", "G. Coetzee",
        "A. Madhwal", "N. Thushara",
    ],
    "Royal Challengers Bengaluru": [
        "V. Kohli", "F. du Plessis", "R. Patidar",
        "G. Maxwell", "C. Green", "D. Karthik",
        "M. Siraj", "Y. Dayal", "K. Sharma",
        "L. Ferguson", "S. Prabhudessai",
    ],
    "Kolkata Knight Riders": [
        "S. Iyer", "P. Salt", "S. Narine",
        "A. Raghuvanshi", "R. Singh", "A. Russell",
        "R. Starc", "V. Arora", "H. Rana",
        "V. Chakravarthy", "S. Sharma",
    ],
    "Rajasthan Royals": [
        "S. Samson", "Y. Jaiswal", "J. Buttler",
        "R. Parag", "D. Jurel", "S. Hetmyer",
        "R. Ashwin", "T. Boult", "A. Khan",
        "Y. Chahal", "A. Maharaj",
    ],
    "Sunrisers Hyderabad": [
        "T. Head", "A. Sharma", "H. Klaasen",
        "A. Markram", "N. Reddy", "A. Samad",
        "P. Cummins", "B. Kumar", "T. Natarajan",
        "M. Markande", "J. Unadkat",
    ],
    "Delhi Capitals": [
        "D. Warner", "P. Shaw", "R. Pant",
        "T. Stubbs", "A. Patel", "T. Shamsi",
        "K. Yadav", "A. Nortje", "I. Sharma",
        "M. Kumar", "J. Fraser-McGurk",
    ],
    "Punjab Kings": [
        "S. Dhawan", "J. Bairstow", "P. Singh",
        "L. Livingstone", "S. Curran", "J. Sharma",
        "H. Patel", "K. Rabada", "A. Singh",
        "R. Chahar", "A. Singh",
    ],
    "Gujarat Titans": [
        "S. Gill", "W. Saha", "B. Sudharsan",
        "D. Miller", "R. Tewatia", "S. Khan",
        "R. Khan", "M. Shami", "M. Sharma",
        "N. Ahmad", "U. Yadav",
    ],
    "Lucknow Super Giants": [
        "K. Rahul", "Q. de Kock", "M. Stoinis",
        "N. Pooran", "D. Hooda", "A. Badoni",
        "K. Pandya", "R. Bishnoi", "M. Khan",
        "Y. Thakur", "N. Ul Haq",
    ],
}


FORMAT_OVERS = {
    "T20": 20,
    "ODI": 50,
}

TEST_MATCH_MAX_OVERS = 450

# Wicket types used by the simulator.
# These are demo probabilities, not real-world statistical rates.
DISMISSAL_TYPES = [
    "bowled",
    "caught",
    "lbw",
    "run out",
    "stumped",
    "hit wicket",
]

DISMISSAL_WEIGHTS = [25, 40, 15, 10, 5, 5]


def get_team_players(team_name):
    """
    Return a simulated 11-player squad for a selected team.

    Unknown teams receive generated demo players.
    """
    if team_name in TEAM_PLAYERS:
        return TEAM_PLAYERS[team_name]

    short_name = team_name[:18].strip()

    return [
        f"{short_name} Player {number}"
        for number in range(1, 12)
    ]


def get_team_bowlers(players):
    """
    Use the later squad members as the bowling group.
    """
    return players[6:11]


def get_innings_teams(
    innings,
    team1="India",
    team2="Australia",
    batting_first="team1",
):
    """
    Innings order follows the selected toss decision.

    Limited overs:
        1: batting-first team
        2: chasing team

    Test demo:
        1: batting-first team
        2: chasing team
        3: chasing team
        4: batting-first team
    """
    if batting_first == "team2":
        first_team = team2
        second_team = team1
    else:
        first_team = team1
        second_team = team2

    first_players = get_team_players(first_team)
    second_players = get_team_players(second_team)

    if innings in (1, 4):
        batting_players = first_players
        bowling_players = second_players
        batting_team = first_team
        bowling_team = second_team
    else:
        batting_players = second_players
        bowling_players = first_players
        batting_team = second_team
        bowling_team = first_team

    return (
        batting_players,
        get_team_bowlers(bowling_players),
        batting_team,
        bowling_team,
    )


def ball_commentary(ball):
    """
    Deterministic fallback commentary.

    This remains available when an AI commentary provider is
    unavailable or has not been configured.
    """
    batter = ball["batter"]
    bowler = ball["bowler"]
    runs = ball["total_runs"]
    dismissal = ball.get("dismissal_kind")
    dismissed_batter = ball.get("dismissed_batter") or batter

    if ball["wicket"]:
        if dismissal == "bowled":
            return (
                f"BOWLED! {dismissed_batter} is clean bowled "
                f"by {bowler}!"
            )

        if dismissal == "caught":
            return (
                f"CAUGHT! {dismissed_batter} is caught out "
                f"off {bowler}'s bowling!"
            )

        if dismissal == "lbw":
            return (
                f"LBW! {dismissed_batter} is given out LBW "
                f"against {bowler}!"
            )

        if dismissal == "run out":
            return (
                f"RUN OUT! {dismissed_batter} is run out "
                "while attempting a run!"
            )

        if dismissal == "stumped":
            return (
                f"STUMPED! {dismissed_batter} is stumped "
                f"off {bowler}'s bowling!"
            )

        if dismissal == "hit wicket":
            return (
                f"HIT WICKET! {dismissed_batter} accidentally "
                "hits their own stumps!"
            )

        return f"WICKET! {dismissed_batter} is out."

    if runs == 6:
        return (
            f"SIX! {batter} hits {bowler} "
            "over the boundary!"
        )

    if runs == 4:
        return f"FOUR! {batter} finds the boundary!"

    if runs == 0:
        return (
            f"Dot ball! {bowler} keeps "
            f"{batter} quiet."
        )

    return (
        f"{runs} run(s). {batter} scores "
        f"against {bowler}."
    )


def get_match_teams(db, match_id):
    match = db.query(Match).filter_by(id=match_id).first()

    if not match:
        return "India", "Australia", "team1"

    return (
        match.team1,
        match.team2,
        getattr(match, "batting_first", "team1"),
    )


def get_innings_state(db, match_id, innings):
    """
    Reconstruct the current batting state from persisted deliveries.

    Handles:
    - Strike rotation after odd total runs.
    - End-of-over strike changes.
    - Dismissal of either batter, including the non-striker.
    - Replacement batters.
    - Illegal deliveries without advancing the legal-ball count.
    """
    team1, team2, batting_first = get_match_teams(
        db, match_id
    )

    batters, _, _, _ = get_innings_teams(
        innings,
        team1,
        team2,
        batting_first,
    )

    rows = (
        db.query(Ball)
        .filter_by(
            match_id=match_id,
            innings=innings,
        )
        .order_by(Ball.seq.asc())
        .all()
    )

    striker = batters[0]
    non_striker = batters[1]

    used = {striker, non_striker}
    next_batter = 2

    legal_balls = 0
    wickets = 0

    for row in rows:
        # The persisted pair is the authoritative pair at the
        # beginning of this delivery.
        if row.striker:
            striker = row.striker

        if row.non_striker:
            non_striker = row.non_striker

        if striker:
            used.add(striker)

        if non_striker:
            used.add(non_striker)

        dismissed = None

        if row.wicket:
            wickets += 1
            dismissed = row.dismissed_batter or row.batter

            # A run-out can dismiss either batter.
            if dismissed == striker:
                dismissed_position = "striker"
            elif dismissed == non_striker:
                dismissed_position = "non_striker"
            else:
                # If older stored data does not identify the
                # dismissed batter, fall back to the striker.
                dismissed = striker
                dismissed_position = "striker"

            replacement = None

            while next_batter < len(batters):
                candidate = batters[next_batter]
                next_batter += 1

                if candidate not in used:
                    replacement = candidate
                    break

            if replacement:
                if dismissed_position == "striker":
                    striker = replacement
                else:
                    non_striker = replacement

                used.add(replacement)

        # Rotate strike using total runs, which also handles
        # completed runs from byes and leg-byes in stored data.
        total_runs = int(row.total_runs or 0)

        if total_runs % 2 == 1:
            striker, non_striker = non_striker, striker

        # Only legal deliveries advance the over.
        if row.legal:
            legal_balls += 1

            if legal_balls % 6 == 0:
                striker, non_striker = non_striker, striker

    while (
        next_batter < len(batters)
        and batters[next_batter] in used
    ):
        next_batter += 1

    return {
        "rows": rows,
        "legal_balls": legal_balls,
        "wickets": wickets,
        "striker": striker,
        "non_striker": non_striker,
        "next_batter": next_batter,
    }


def innings_runs(db, match_id, innings):
    return (
        db.query(func.sum(Ball.total_runs))
        .filter_by(
            match_id=match_id,
            innings=innings,
        )
        .scalar() or 0
    )


def innings_complete(state, match_format):
    if state["wickets"] >= 10:
        return True

    if match_format in FORMAT_OVERS:
        max_balls = FORMAT_OVERS[match_format] * 6
        return state["legal_balls"] >= max_balls

    return False


def get_current_innings(db, match_id, match_format):
    total_innings = 4 if match_format == "TEST" else 2

    for innings in range(1, total_innings + 1):
        state = get_innings_state(
            db,
            match_id,
            innings,
        )

        if innings_complete(state, match_format):
            continue

        if match_format in FORMAT_OVERS and innings == 2:
            target = innings_runs(db, match_id, 1) + 1

            if innings_runs(db, match_id, 2) >= target:
                continue

        if match_format == "TEST" and innings == 4:
            target = (
                innings_runs(db, match_id, 1)
                + innings_runs(db, match_id, 3)
                - innings_runs(db, match_id, 2)
                + 1
            )

            target = max(1, target)

            if innings_runs(db, match_id, 4) >= target:
                continue

        return innings

    return None


def create_next_ball(
    db: Session,
    match_id="demo",
    match_format="T20",
):
    match = db.query(Match).filter_by(id=match_id).first()

    if not match:
        return None

    match_format = (match.match_format or match_format).upper()

    if match_format not in ("T20", "ODI", "TEST"):
        raise ValueError(
            "Format must be T20, ODI or TEST"
        )

    if match.status != "LIVE":
        return None

    innings = get_current_innings(
        db,
        match_id,
        match_format,
    )

    if innings is None:
        match.status = "COMPLETED"
        db.commit()
        return None

    state = get_innings_state(
        db,
        match_id,
        innings,
    )

    if match_format == "TEST":
        total_legal_balls = (
            db.query(func.count(Ball.id))
            .filter_by(
                match_id=match_id,
                legal=True,
            )
            .scalar() or 0
        )

        if total_legal_balls >= TEST_MATCH_MAX_OVERS * 6:
            match.status = "COMPLETED"
            db.commit()
            return None

    batters, bowlers, batting_team, bowling_team = (
        get_innings_teams(
            innings,
            match.team1,
            match.team2,
            match.batting_first,
        )
    )

    striker = state["striker"]
    non_striker = state["non_striker"]

    if not striker or not non_striker:
        return None

    legal_count = state["legal_balls"]
    over, ball_no = divmod(legal_count, 6)

    bowler = bowlers[over % len(bowlers)]

    runs = random.choices(
        [0, 1, 2, 3, 4, 6],
        weights=[30, 34, 12, 2, 16, 6],
    )[0]

    wicket = random.random() < 0.025
    dismissal_kind = None
    dismissed_batter = None

    if wicket:
        runs = 0

        dismissal_kind = random.choices(
            DISMISSAL_TYPES,
            weights=DISMISSAL_WEIGHTS,
            k=1,
        )[0]

        # Run outs can dismiss either batter.
        if (
            dismissal_kind == "run out"
            and random.random() < 0.25
        ):
            dismissed_batter = non_striker
        else:
            dismissed_batter = striker

    # Use the highest persisted sequence for this match.
    # A unique database constraint should additionally protect
    # against concurrent simulator instances.
    last_seq = (
        db.query(func.max(Ball.seq))
        .filter(Ball.match_id == match_id)
        .scalar()
    )

    seq = (last_seq or 0) + 1

    data = {
        "type": "ball",
        "seq": seq,
        "innings": innings,
        "over": over,
        "ball": ball_no + 1,
        "batter": striker,
        "striker": striker,
        "non_striker": non_striker,
        "bowler": bowler,
        "runs": runs,
        "total_runs": runs,
        "wicket": wicket,
        "dismissed_batter": dismissed_batter,
        "dismissal_kind": dismissal_kind,
        "legal": True,
        "batting_team": batting_team,
        "bowling_team": bowling_team,
    }

    data["commentary"] = ball_commentary(data)

    row = Ball(
        match_id=match_id,
        **{
            key: value
            for key, value in data.items()
            if key not in (
                "type",
                "batting_team",
                "bowling_team",
            )
        },
    )

    db.add(row)
    match.current_innings = innings

    db.commit()
    db.refresh(row)

    data["id"] = row.id

    return data


def score_completed_overs(db: Session, match_id: str):
    """
    Score predictions for completed overs.

    All deliveries contribute to the over's total runs, including
    illegal deliveries. Only legal deliveries determine whether
    the over has finished.

    Exact bucket: 10 points.
    Adjacent bucket: 3 points.
    Other bucket: 0 points.
    """
    groups = (
        db.query(
            Ball.innings,
            Ball.over,
        )
        .filter_by(match_id=match_id)
        .group_by(
            Ball.innings,
            Ball.over,
        )
        .all()
    )

    order = ["0-5", "6-10", "11+"]

    for innings, over in groups:
        count = (
            db.query(func.count(Ball.id))
            .filter_by(
                match_id=match_id,
                innings=innings,
                over=over,
                legal=True,
            )
            .scalar() or 0
        )

        # Do not score an incomplete over.
        if count < 6:
            continue

        # Sum every delivery in the over, not just legal balls.
        total = (
            db.query(func.sum(Ball.total_runs))
            .filter_by(
                match_id=match_id,
                innings=innings,
                over=over,
            )
            .scalar() or 0
        )

        predictions = (
            db.query(Prediction)
            .filter_by(
                match_id=match_id,
                innings=innings,
                over=over,
                scored=False,
            )
            .all()
        )

        actual = (
            "0-5" if total <= 5
            else "6-10" if total <= 10
            else "11+"
        )

        for prediction in predictions:
            if prediction.bucket not in order:
                prediction.points = 0
                prediction.scored = True
                continue

            distance = abs(
                order.index(prediction.bucket)
                - order.index(actual)
            )

            prediction.points = (
                10 if distance == 0
                else 3 if distance == 1
                else 0
            )

            prediction.scored = True

    db.commit()
