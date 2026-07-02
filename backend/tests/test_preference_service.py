"""Regression tests for the Preference schema fix — see docs/DATABASE.md and
docs/ARCHITECTURE_AUDIT.md. Proves two users can genuinely have the same preference key."""

import pytest

from app.services.preference_service import PreferenceService


@pytest.mark.asyncio
async def test_two_users_can_share_the_same_preference_key(db_session):
    """This is the exact bug that was fixed: `key` alone used to be the primary key, so a
    second user setting "tone" would either corrupt the first user's row or violate a
    uniqueness constraint. Neither should happen now."""
    service = PreferenceService(db_session)

    pref_a = await service.set("tone", "concise", user_id="user-a")
    pref_b = await service.set("tone", "playful", user_id="user-b")

    assert pref_a.id != pref_b.id
    assert pref_a.value == "concise"
    assert pref_b.value == "playful"

    a_prefs = await service.list(user_id="user-a")
    b_prefs = await service.list(user_id="user-b")
    assert [p.value for p in a_prefs if p.key == "tone"] == ["concise"]
    assert [p.value for p in b_prefs if p.key == "tone"] == ["playful"]


@pytest.mark.asyncio
async def test_setting_same_key_twice_for_same_user_updates_in_place(db_session):
    service = PreferenceService(db_session)

    first = await service.set("timezone", "UTC", user_id="user-a")
    second = await service.set("timezone", "America/New_York", user_id="user-a")

    assert first.id == second.id  # same row, updated — not a duplicate
    all_prefs = await service.list(user_id="user-a")
    assert len([p for p in all_prefs if p.key == "timezone"]) == 1


@pytest.mark.asyncio
async def test_anonymous_preferences_still_work_without_a_user(db_session):
    """user_id=None (no auth) must keep working exactly as before this fix — see
    docs/AUTH.md on why enforcement isn't switched on yet."""
    service = PreferenceService(db_session)
    pref = await service.set("response_style", "brief", user_id=None)
    assert pref.user_id is None

    updated = await service.set("response_style", "detailed", user_id=None)
    assert updated.id == pref.id
    assert updated.value == "detailed"
