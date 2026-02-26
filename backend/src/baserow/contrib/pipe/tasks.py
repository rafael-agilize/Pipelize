"""
Celery periodic tasks for the Pipe module.

sla_check_task runs every minute as a Singleton to bulk-update card SLA statuses.
Duplicate invocations are silently dropped (raise_on_duplicate=False).
"""
from datetime import timedelta

from celery_singleton import Singleton

from baserow.config.celery import app

SLA_CHECK_MINUTES = 1
SLA_CHECK_TIME_LIMIT = 60 * SLA_CHECK_MINUTES


@app.task(
    base=Singleton,
    queue="pipe_sla",
    raise_on_duplicate=False,
    soft_time_limit=SLA_CHECK_TIME_LIMIT,
    time_limit=SLA_CHECK_TIME_LIMIT,
    lock_expiry=SLA_CHECK_TIME_LIMIT,
)
def sla_check_task():
    """
    Bulk-sweep all active cards and update SLA statuses.

    Runs every SLA_CHECK_MINUTES minute(s) as a Celery Singleton.
    Duplicate invocations are silently dropped.
    """
    from baserow.contrib.pipe.services.sla import SLAHandler

    SLAHandler.run_sla_sweep()


@app.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(
        timedelta(minutes=SLA_CHECK_MINUTES),
        sla_check_task.s(),
    )
