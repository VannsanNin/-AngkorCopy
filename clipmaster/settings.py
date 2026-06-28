from PyQt6.QtCore import QSettings


class Settings:
    def __init__(self):
        self.settings = QSettings('AngkorCopy', 'AngkorCopy')

    @property
    def dark_mode(self):
        return self.settings.value('dark_mode', False, type=bool)

    @dark_mode.setter
    def dark_mode(self, value):
        self.settings.setValue('dark_mode', value)
        self.settings.sync()

    @property
    def max_entries(self):
        return self.settings.value('max_entries', 1000, type=int)

    @max_entries.setter
    def max_entries(self, value):
        self.settings.setValue('max_entries', value)
        self.settings.sync()

    @property
    def poll_interval(self):
        return self.settings.value('poll_interval', 0.3, type=float)

    @poll_interval.setter
    def poll_interval(self, value):
        self.settings.setValue('poll_interval', value)
        self.settings.sync()

    @property
    def start_on_login(self):
        return self.settings.value('start_on_login', True, type=bool)

    @start_on_login.setter
    def start_on_login(self, value):
        self.settings.setValue('start_on_login', value)
        self.settings.sync()

    @property
    def exclude_sensitive(self):
        return self.settings.value('exclude_sensitive', True, type=bool)

    @exclude_sensitive.setter
    def exclude_sensitive(self, value):
        self.settings.setValue('exclude_sensitive', value)
        self.settings.sync()

    @property
    def popup_width(self):
        return self.settings.value('popup_width', 520, type=int)

    @popup_width.setter
    def popup_width(self, value):
        self.settings.setValue('popup_width', value)
        self.settings.sync()

    @property
    def popup_height(self):
        return self.settings.value('popup_height', 600, type=int)

    @popup_height.setter
    def popup_height(self, value):
        self.settings.setValue('popup_height', value)
        self.settings.sync()
