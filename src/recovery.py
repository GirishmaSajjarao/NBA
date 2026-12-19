from .utils import now
import logging


def failure(s, stage, error):
    logging.error("Stage %s failed (%s)", stage, type(error).__name__)
    s.setdefault("log", []).append(
        dict(
            at=now(),
            stage=stage,
            status=type(error).__name__,
            message=str(error)[:200],
            impact="No failed result committed. Previous successful outputs retained.",
        )
    )
