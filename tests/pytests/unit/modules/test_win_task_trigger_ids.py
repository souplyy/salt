import salt.modules.win_task as win_task


class Trigger:
    def __init__(self, trigger_id):
        self.Id = trigger_id


class Triggers:
    def __init__(self, trigger_ids):
        self._triggers = [Trigger(trigger_id) for trigger_id in trigger_ids]

    @property
    def Count(self):
        return len(self._triggers)

    def Item(self, index):
        return self._triggers[index - 1]


def test_next_trigger_id_preserves_first_id():
    assert win_task._next_trigger_id(Triggers([]), "Daily") == "Daily_ID1"


def test_next_trigger_id_skips_existing_ids_for_type():
    triggers = Triggers(["Daily_ID1", "Weekly_ID1", "Daily_ID2"])

    assert win_task._next_trigger_id(triggers, "Daily") == "Daily_ID3"
    assert win_task._next_trigger_id(triggers, "Weekly") == "Weekly_ID2"
