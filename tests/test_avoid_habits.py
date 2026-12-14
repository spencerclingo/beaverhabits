"""Bad-habit (AVOID) tracking: model, storage, streaks, API schema, import."""

import datetime
import json

import pytest

from beaverhabits.core.completions import CStatus, avoid_stats, get_habit_date_completion
from beaverhabits.routes.api import CreateHabit, Tick, UpdateHabit
from beaverhabits.storage.dict import DictHabitList
from beaverhabits.storage.storage import DayState, HabitKind

TODAY = datetime.date(2026, 12, 14)
DAY = datetime.timedelta(days=1)


def make_list(habits):
    return DictHabitList({"habits": habits})


async def make_avoid(name="No soda"):
    habit_list = make_list([])
    habit_id = await habit_list.add(name, kind=HabitKind.AVOID)
    return habit_list, await habit_list.get_habit_by(habit_id)


def test_legacy_data_defaults_to_build():
    habit_list = make_list(
        [
            {
                "id": "legacy",
                "name": "Read",
                "records": [{"day": "2026-12-13", "done": True}],
            }
        ]
    )
    habit = habit_list.habits[0]
    assert habit.kind == HabitKind.BUILD
    assert habit.ticked_days == [datetime.date(2026, 12, 13)]
    assert habit.slipped_days == []
    assert habit.records[0].state is None


@pytest.mark.asyncio
async def test_avoid_day_states_round_trip_through_json():
    habit_list, habit = await make_avoid()
    await habit.tick(TODAY - 2 * DAY, True, state=DayState.CLEAN)
    await habit.tick(TODAY - DAY, False, "two cans", state=DayState.SLIPPED)
    # Note-only day stays unlogged, not a slip.
    await habit.tick(TODAY, False, "tempted at lunch", state=None)

    # Both storage backends persist this same dict as JSON
    # (USER_DISK file / DATABASE JSON column), as does export.
    exported = json.loads(json.dumps(habit_list.data))
    restored = DictHabitList(exported).habits[0]

    assert restored.kind == HabitKind.AVOID
    assert restored.ticked_days == [TODAY - 2 * DAY]
    assert restored.slipped_days == [TODAY - DAY]
    assert restored.record_by(TODAY).state is None
    assert restored.record_by(TODAY).text == "tempted at lunch"
    assert restored.record_by(TODAY - DAY).text == "two cans"


@pytest.mark.asyncio
async def test_legacy_boolean_tick_maps_to_clean_and_slipped():
    _, habit = await make_avoid()
    record = await habit.tick(TODAY - DAY, True)
    assert record.state == DayState.CLEAN and record.done
    record = await habit.tick(TODAY, False)
    assert record.state == DayState.SLIPPED and not record.done


@pytest.mark.asyncio
async def test_clearing_state_keeps_note_and_unlogs_day():
    _, habit = await make_avoid()
    await habit.tick(TODAY, False, "slipped", state=DayState.SLIPPED)
    record = await habit.tick(TODAY, False, state=None)
    assert record.state is None
    assert record.text == "slipped"
    assert habit.slipped_days == []


@pytest.mark.asyncio
async def test_build_habit_tick_unchanged():
    habit_list = make_list([])
    habit_id = await habit_list.add("Read")
    habit = await habit_list.get_habit_by(habit_id)
    assert habit.kind == HabitKind.BUILD
    record = await habit.tick(TODAY, True, "1 Nephi 1:5")
    assert record.done and record.state is None
    assert "state" not in habit.data["records"][0]


@pytest.mark.asyncio
async def test_clean_streak_unlogged_today_does_not_break():
    _, habit = await make_avoid()
    for offset in (3, 2, 1):
        await habit.tick(TODAY - offset * DAY, True, state=DayState.CLEAN)
    stats = avoid_stats(habit, TODAY)
    assert stats == {
        "current_streak": 3,
        "longest_streak": 3,
        "clean_days": 3,
        "slipped_days": 0,
    }


@pytest.mark.asyncio
async def test_slip_breaks_streak_and_counts():
    _, habit = await make_avoid()
    for offset in (5, 4, 3):
        await habit.tick(TODAY - offset * DAY, True, state=DayState.CLEAN)
    await habit.tick(TODAY - 2 * DAY, False, state=DayState.SLIPPED)
    await habit.tick(TODAY - DAY, True, state=DayState.CLEAN)
    # Unlogged today: streak ending yesterday survives.
    stats = avoid_stats(habit, TODAY)
    assert stats["current_streak"] == 1
    assert stats["longest_streak"] == 3
    assert stats["clean_days"] == 4
    assert stats["slipped_days"] == 1

    # Slipping today zeroes the current streak.
    await habit.tick(TODAY, False, state=DayState.SLIPPED)
    assert avoid_stats(habit, TODAY)["current_streak"] == 0


@pytest.mark.asyncio
async def test_unlogged_gap_breaks_longest_streak():
    _, habit = await make_avoid()
    await habit.tick(TODAY - 3 * DAY, True, state=DayState.CLEAN)
    await habit.tick(TODAY - DAY, True, state=DayState.CLEAN)
    stats = avoid_stats(habit, TODAY)
    assert stats["longest_streak"] == 1
    assert stats["current_streak"] == 1


@pytest.mark.asyncio
async def test_completion_status_includes_slipped():
    _, habit = await make_avoid()
    await habit.tick(TODAY - DAY, True, state=DayState.CLEAN)
    await habit.tick(TODAY, False, state=DayState.SLIPPED)
    status = get_habit_date_completion(habit, TODAY - DAY, TODAY)
    assert status[TODAY - DAY] == [CStatus.DONE]
    assert status[TODAY] == [CStatus.SLIPPED]


@pytest.mark.asyncio
async def test_import_merge_preserves_kind_state_and_notes():
    habit_list, habit = await make_avoid()
    await habit.tick(TODAY - DAY, True, state=DayState.CLEAN)

    other = DictHabitList(json.loads(json.dumps(habit_list.data)))
    other_habit = other.habits[0]
    await other_habit.tick(TODAY, False, "party", state=DayState.SLIPPED)

    await habit_list.merge(other)
    merged = habit_list.habits[0]
    assert merged.kind == HabitKind.AVOID
    assert merged.ticked_days == [TODAY - DAY]
    assert merged.slipped_days == [TODAY]
    assert merged.record_by(TODAY).text == "party"


@pytest.mark.asyncio
async def test_copy_preserves_kind():
    _, habit = await make_avoid()
    assert habit.copy().kind == HabitKind.AVOID


def test_api_schemas_accept_kind_and_state():
    assert CreateHabit(name="Read").kind == HabitKind.BUILD
    assert CreateHabit(name="No soda", kind="avoid").kind == HabitKind.AVOID
    assert UpdateHabit(kind="avoid").kind == HabitKind.AVOID
    tick = Tick(date="14-12-2026", state="slipped")
    assert tick.state == "slipped" and tick.done is None
    # Legacy payload still valid.
    assert Tick(date="14-12-2026", done=True).done is True
