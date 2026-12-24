from aiogram.fsm.state import State, StatesGroup



class SalonProfileStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_address = State()


class AddServiceStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_duration = State()
    waiting_for_price = State()


class EditServiceStates(StatesGroup):
    waiting_for_new_price = State()


