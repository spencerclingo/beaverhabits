import datetime
from collections import defaultdict
from enum import Enum, auto

from beaverhabits.logger import logger
from beaverhabits.storage.storage import EVERY_DAY, Habit, HabitFrequency
from beaverhabits.utils import date_move, get_period_fist_day, timeit

CStatus = Enum("CStatus", [("DONE", auto()), ("PERIOD_DONE", auto()), ("SLIPPED", auto())])


def done(
    habit: Habit, start: datetime.date, end: datetime.date
) -> dict[datetime.date, CStatus] | None:
    result = {day: CStatus.DONE for day in habit.ticked_days if start <= day <= end}
    # AVOID habits: slipped days are explicit, unlogged days stay absent.
    result.update(
        {day: CStatus.SLIPPED for day in habit.slipped_days if start <= day <= end}
    )
    return result


def avoid_stats(habit: Habit, today: datetime.date) -> dict[str, int]:
    """Clean-streak stats for an AVOID habit.

    An unlogged today does not break a streak ending yesterday (matching
    how an unticked today behaves for BUILD habits); a slipped today, or
    any unlogged/slipped earlier day, does.
    """
    clean = set(habit.ticked_days)

    current = 0
    day = today if today in clean else today - datetime.timedelta(days=1)
    if today not in clean and today in set(habit.slipped_days):
        day = None
    while day is not None and day in clean:
        current += 1
        day -= datetime.timedelta(days=1)

    longest = run = 0
    previous = None
    for day in sorted(clean):
        run = run + 1 if previous and (day - previous).days == 1 else 1
        longest = max(longest, run)
        previous = day

    return {
        "current_streak": current,
        "longest_streak": longest,
        "clean_days": len(clean),
        "slipped_days": len(set(habit.slipped_days)),
    }


class PeriodIterator:
    def __init__(self, days: list[datetime.date], period: HabitFrequency):
        self.i = 0
        self.days = days
        self.period = period

    def __iter__(self):
        return self

    def __next__(self):
        if self.i >= len(self.days):
            raise StopIteration

        start = get_period_fist_day(self.days[self.i], self.period.period_type)
        end = date_move(start, self.period.period_count, self.period.period_type)
        self.i += 1
        return start, end


@timeit(3)
def period(
    habit: Habit, start: datetime.date, end: datetime.date
) -> dict[datetime.date, CStatus] | None:
    # Example:
    # - Ride mountain bike twice a week
    # - Visit my mother every second weekend
    p = habit.period
    if not p:
        return

    # Ignore default (everyday)
    if p == EVERY_DAY:
        return

    # Cache
    days_min = date_move(start, -p.period_count, p.period_type)
    days_max = date_move(end, p.period_count, p.period_type)
    cache = [x for x in habit.ticked_days if days_min <= x <= days_max]
    logger.debug(f"cache: {cache}, {days_min} <= day <= {days_max}")

    # Iterate over the completion days
    result: set[datetime.date] = set()
    for left, right in PeriodIterator(cache, p):
        # Identify current period start point
        done_days = sum(1 for d in cache if left <= d < right)
        logger.debug(
            f"Start: {left}, End: {right}, done: {done_days}, target: {p.target_count}"
        )
        if done_days >= p.target_count:
            # Mark them as completed
            for i in range((right - left).days):
                result.add(left + datetime.timedelta(days=i))

    return {day: CStatus.PERIOD_DONE for day in result}


COMPLETION_HANDLERS = [period, done]


def get_habit_date_completion(
    habit: Habit, start: datetime.date, end: datetime.date
) -> dict[datetime.date, list[CStatus]]:
    result = defaultdict(list)
    for handler in COMPLETION_HANDLERS:
        completion = handler(habit, start, end)
        if not completion:
            continue
        for day, status in completion.items():
            result[day].append(status)
    return result
