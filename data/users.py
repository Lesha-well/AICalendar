import json


class UsersData:
    def __init__(self, file_name="users.json"):
        self.file_name = file_name

    @property
    def data(self):
        try:
            with open(self.file_name, "r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            raise FileNotFoundError("Не удалось найти данные пользователей")
        except json.decoder.JSONDecodeError:
            raise ValueError("Не удалось получить данные из json")
        except Exception as err:
            raise err

    @data.setter
    def data(self, data):
        try:
            with open(self.file_name, "w", encoding="utf-8") as file:
                json.dump(data, file)
        except FileNotFoundError:
            raise FileNotFoundError("Не удалось найти данные пользователей")
        except Exception as err:
            raise err

    def add_user_with_timezone(self, user_id: str, user_timezone: str):
        try:
            data = self.data
            if str(user_id) not in data["users"]:
                data["users"][str(user_id)] = {"timezone": user_timezone, "limit": 20}
            else:
                data["users"][str(user_id)]["timezone"] = user_timezone
            self.data = data
        except Exception as err:
            raise err

    def get_user_timezone(self, user_id: str):
        data = self.data
        return data["users"][str(user_id)]["timezone"]

    def get_user_limit(self, user_id: str):
        data = self.data
        return data["users"][str(user_id)]["limit"]

    def decrement_user_limit(self, user_id: str) -> int:
        data = self.data
        data["users"][str(user_id)]["limit"] -= 1
        self.data = data
        return data["users"][str(user_id)]["limit"]


USERS_DATA = UsersData()
