
from collections import defaultdict

from app.database import SessionLocal
from app.models import Ball

db = SessionLocal()

try:
    matches = defaultdict(list)

    rows = (
        db.query(Ball)
        .order_by(
            Ball.match_id.asc(),
            Ball.seq.asc(),
            Ball.created_at.asc(),
            Ball.id.asc()
        )
        .all()
    )

    for ball in rows:
        matches[ball.match_id].append(ball)

    repaired = 0

    for match_id, balls in matches.items():
        # First move every sequence to a unique temporary negative value.
        # This avoids collisions with existing sequence numbers.
        for index, ball in enumerate(balls, start=1):
            ball.seq = -index

        db.flush()

        # Then assign the final consecutive positive sequence numbers.
        for new_seq, ball in enumerate(balls, start=1):
            if ball.seq != new_seq:
                repaired += 1
            ball.seq = new_seq

        db.flush()

    db.commit()

    print("Ball sequence repair completed successfully.")
    print("Matches repaired:", len(matches))
    print("Deliveries preserved:", len(rows))
    print("Sequence values updated:", repaired)

except Exception:
    db.rollback()
    raise

finally:
    db.close()
