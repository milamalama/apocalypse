import random
import sys
import json
import os

SAVE_FILE = "survival_save.json"


#КЛАСС ВРАГА
class Enemy:
    def __init__(self, name, health, damage, description=""):
        self.name = name #имя
        self.health = health #текущее здоровье
        self.max_health = health #максимальное здоровье
        self.damage = damage #урон
        self.description = description #описание

    #Проверяет жив или нет
    def is_alive(self):
        return self.health > 0

    #Наносит урон и выводит сообщение о нанесённом уроне
    def take_damage(self, amount):
        self.health -= amount
        if self.health < 0:
            self.health = 0
        print(f" {self.name} получил {amount} урона! Осталось: {self.health}")


# КЛАСС АРТЕФАКТА
class Artifact:
    def __init__(self, name, description, is_weapon=False, is_protective=False):
        self.name = name #имя
        self.description = description #описание
        self.is_weapon = is_weapon #для арбалета
        self.is_protective = is_protective #для амулета

    #Превращает объекты в словарь, чтобы можно было сохранить
    def to_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "is_weapon": self.is_weapon,
            "is_protective": self.is_protective
        }

    #Восстанавливает объект из словаря
    @classmethod
    def from_dict(cls, data):
        return cls(
            name=data["name"],
            description=data["description"],
            is_weapon=data["is_weapon"],
            is_protective=data["is_protective"]
        )

    #Чтобы при выводе показывалось название артефакта
    def __str__(self):
        return self.name

    #Сравнивает артефакты по названию, чтоб не было дубликатов
    def __eq__(self, other):
        return isinstance(other, Artifact) and self.name == other.name


# КЛАСС ИГРОКА
class Player:
    def __init__(self):
        self.artifacts = [] #инвентарь
        self.visited_locations = [] #какие локации посетил
        self.alive = True #жив или нет
        self.found_base = False #нашёл базу или нет
        self.health = 100 #здоровье

    #Добавляет артифакт, но не дублирует
    def add_artifact(self, artifact):
        if not any(art.name == artifact.name for art in self.artifacts):
            self.artifacts.append(artifact)
            print(f" Вы получили артефакт: {artifact.name} — {artifact.description}")

    #Проверяет есть ли этот артефакт
    def has_artifact(self, name):
        return any(art.name == name for art in self.artifacts)

    #Проверяет есть ли арбалет
    def has_weapon(self):
        return any(art.is_weapon for art in self.artifacts)

    #Проверяет есть ли амулет
    def has_protection(self):
        return any(art.is_protective for art in self.artifacts)

    #Выводит инвентарь
    def inventory(self):
        if not self.artifacts:
            return "Пусто"
        return ", ".join(str(art) for art in self.artifacts)

    #Выводит здоровье и инвентарь
    def show_status(self):
        print(f" Здоровье: {self.health} |  Инвентарь: {self.inventory()}")

    #Наносит урон
    def take_damage(self, amount):
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False
        print(f" Вы получили {amount} урона! Здоровье: {self.health}")

    #Переводит всё в словарь для сохранения
    def to_dict(self):
        return {
            "artifacts": [art.to_dict() for art in self.artifacts],
            "visited_locations": list(set(self.visited_locations)),
            "alive": self.alive,
            "found_base": self.found_base,
            "health": self.health
        }

    #Возвращает из словаря
    def from_dict(self, data, all_artifacts):
        self.artifacts = []
        for art_data in data["artifacts"]:
            name = art_data["name"]
            if name in all_artifacts:
                self.artifacts.append(all_artifacts[name])
            else:
                self.artifacts.append(Artifact.from_dict(art_data))
        self.visited_locations = data["visited_locations"]
        self.alive = data["alive"]
        self.found_base = data["found_base"]
        self.health = data.get("health", 100)


# КЛАСС ИГРЫ
class Game:
    def __init__(self):
        self.player = Player()
        self.running = True
        #словарь всех артифактов
        self.all_artifacts = {
            "Вода": Artifact("Вода", "Питьевая вода. Восстанавливает силы."),
            "Еда": Artifact("Еда", "Консервы и сухпаёк. Без еды вы не протянете долго."),
            "Арбалет": Artifact("Арбалет", "Единственное оружие, способное убить отродье.", is_weapon=True),
            "Пистолет": Artifact("Пистолет", "Полезен против мародёров, но бесполезен против отродий."),
            "Теплая одежда": Artifact("Теплая одежда", "Спасает от холода в ночное время."),
            "Амулет от отродий": Artifact("Амулет от отродий", "Отпугивает отродий на некоторое время.",
                                          is_protective=True),
            "Рация": Artifact("Рация", "Позволяет связаться с выжившими... если повезёт."),
            "Карта выживших": Artifact("Карта выживших", "Указывает путь к базе.")
        }

        #описание всех локаций
        self.location_descriptions = {
            "crossroads": "Вы стоите на разрушенном перекрёстке. Вокруг — руины.",
            "bunker": "Темный, пыльный бункер. В пыли на столе лежит свёрнутая карта...",
            "hospital": "Стены в трещинах, повсюду кровь...",
            "rift_zone": "Из глубокой трещины в земле доносится жуткий вой. Над разломом кружат дьявольские отродья!",
            "radio_tower": "Вы нашли старую радиовышку. Возможно, здесь можно найти рацию или сигнал с базы.",
            "survivor_base": "Ворота с колючей проволокой... Люди в масках машут вам! Вы нашли базу!",
            "military_warehouse": "Ржавые ворота ведут на заброшенный военный склад. Слышны странные звуки изнутри..."
        }

    #Выводит описание локаций, добавляет в список посещённых
    def enter_location(self, loc_key):
        print(f"\n {self.location_descriptions[loc_key]}")
        if loc_key not in self.player.visited_locations:
            self.player.visited_locations.append(loc_key)
        if loc_key == "crossroads":
            self.crossroads_event(self.player)
        elif loc_key == "bunker":
            self.bunker_event(self.player)
        elif loc_key == "hospital":
            self.hospital_event(self.player)
        elif loc_key == "rift_zone":
            self.rift_event(self.player)
        elif loc_key == "radio_tower":
            self.radio_tower_event(self.player)
        elif loc_key == "survivor_base":
            self.base_event(self.player)
        elif loc_key == "military_warehouse":
            self.military_warehouse_event(self.player)

    #Главное меню, выбор направления (если есть карта, появляется военный склад)
    def crossroads_event(self, player):
        options = ["налево (бункер)", "направо (госпиталь)", "прямо (разлом)"]
        if player.has_artifact("Карта выживших"):
            options.append("на север (военный склад)")
        choice = self.get_choice("Куда пойдёте?", options)
        if choice == "1":
            self.enter_location("bunker")
        elif choice == "2":
            self.enter_location("hospital")
        elif choice == "3":
            self.enter_location("rift_zone")
        elif choice == "4" and player.has_artifact("Карта выживших"):
            self.enter_location("military_warehouse")

    #Даёт карту
    def bunker_event(self, player):
        print("Вы входите в старый бункер. В пыли на столе лежит нечто важное...")
        if not player.has_artifact("Карта выживших"):
            player.add_artifact(self.all_artifacts["Карта выживших"])
            print("Вы берёте потрёпанную карту — на ней чётко отмечена база выживших на севере!")
        else:
            print("Вы уже забрали карту. Больше здесь ничего полезного нет.")

    #Даёт воду и еду
    def hospital_event(self, player):
        print("Вы осторожно заходите в разрушенный госпиталь. В коробках у входа ещё остались припасы...")
        got_something = False
        if not player.has_artifact("Вода"):
            player.add_artifact(self.all_artifacts["Вода"])
            got_something = True
        if not player.has_artifact("Еда"):
            player.add_artifact(self.all_artifacts["Еда"])
            got_something = True
        if not got_something:
            print("Вы уже забрали всю еду и воду отсюда в прошлый раз.")
        else:
            print("Вы пополнили запасы воды и еды!")

    #Победа над отродьями, если есть арбалет. Побег, если есть амулет. Иначе - смерть
    def rift_event(self, player):
        print(" Дьявольские отродья заметили вас!")
        if player.has_weapon():
            print("Вы достаёте арбалет и убиваете отродье! Путь свободен.")
            if not player.has_artifact("Карта выживших") and random.random() < 0.4:
                player.add_artifact(self.all_artifacts["Карта выживших"])
        elif player.has_protection():
            print("Амулет отпугивает отродий! Вы успеваете убежать.")
        else:
            print("У вас нет защиты и оружия... Отродья настигают вас.")
            player.alive = False

    #Даёт рацию, либо возможно карту
    def radio_tower_event(self, player):
        if player.has_artifact("Рация"):
            print("Вы уже здесь были.")
            return
        print("На столе лежит рация!")
        player.add_artifact(self.all_artifacts["Рация"])
        if random.random() < 0.6:
            print("Вы ловите сигнал: '...база... север... держитесь...'")
            if not player.has_artifact("Карта выживших"):
                player.add_artifact(self.all_artifacts["Карта выживших"])

    #Игрок нашёл базу - победа
    def base_event(self, player):
        print(" Вы нашли базу выживших! Люди принимают вас с радостью.")
        player.found_base = True

    #Встреча с выжившим
    def meet_survivor(self, player):
        if player.has_artifact("Арбалет"):
            print("Вы видите того же выжившего вдалеке... Он машет, но вы уже всё обсудили.")
            return

        print("\n На тропе вы замечаете измождённого выжившего. Он подходит ближе.")
        print("— У меня есть арбалет... единственный, что работает против этих тварей.")
        print("— Но я голоден. Отдай мне еду или воду — и он твой.")

        tradable = []
        if player.has_artifact("Еда"):
            tradable.append("Еда")
        if player.has_artifact("Вода"):
            tradable.append("Вода")

        if not tradable:
            print("— У тебя ничего нет... Тогда я не рискую.")
            print("Выживший уходит.")
            return

        print("\nЧто вы готовы отдать?")
        for i, item in enumerate(tradable, 1):
            print(f"{i}. {item}")
        choice = input("Ваш выбор (номер): ").strip()

        if choice.isdigit() and 1 <= int(choice) <= len(tradable):
            give_item = tradable[int(choice) - 1]
            player.artifacts = [a for a in player.artifacts if a.name != give_item]
            print(f"Вы отдали: {give_item}")
            player.add_artifact(self.all_artifacts["Арбалет"])
            print("— Спасибо... Держи. Без этого ты не выживешь.")
        else:
            print("Выживший пожимает плечами и уходит.")

    #Бой с мародёром
    def combat(self, player, enemy):
        print(f"\n  БОЙ НАЧАЛСЯ! Вы сражаетесь с {enemy.name}!")
        if enemy.description:
            print(f"«{enemy.description}»")

        while player.alive and enemy.is_alive():
            print(f"\n--- [Ход игрока] ---")
            player.show_status()
            print(f" {enemy.name}: {enemy.health}/{enemy.max_health} HP")

            print("\nВаши действия:")
            actions = ["1. Атаковать", "2. Уклониться", "3. Использовать предмет"]
            for act in actions:
                print(act)

            choice = input("Ваш выбор: ").strip()

            if choice == "1":
                if player.has_artifact("Арбалет"):
                    damage = random.randint(25, 40)
                    print("Вы стреляете из арбалета!")
                elif player.has_artifact("Пистолет"):
                    damage = random.randint(20, 30)
                    print("Вы стреляете из пистолета!")
                else:
                    damage = random.randint(5, 15)
                    print("Вы атакуете кулаками!")
                enemy.take_damage(damage)

            elif choice == "2":
                dodge = random.random() < 0.5
                print("Вы пытаетесь уклониться...")
                if dodge:
                    print(" Успешное уклонение! Следующая атака врага будет заблокирована.")
                    player._dodge_next = True
                else:
                    print(" Не удалось уклониться.")

            elif choice == "3":
                usable = [art for art in player.artifacts if art.name in ("Еда", "Вода")]
                if not usable:
                    print("Нет предметов для использования!")
                    continue
                print("Доступные предметы:")
                for i, art in enumerate(usable, 1):
                    print(f"{i}. {art.name}")
                use_choice = input("Что использовать? ").strip()
                if use_choice.isdigit() and 1 <= int(use_choice) <= len(usable):
                    item = usable[int(use_choice) - 1]
                    heal = 30 if item.name == "Еда" else 20
                    player.health = min(100, player.health + heal)
                    print(f"Вы использовали {item.name} и восстановили {heal} HP!")
                    player.artifacts.remove(item)
                else:
                    print("Отмена.")
                    continue
            else:
                print("Пропуск хода.")

            if enemy.is_alive():
                print(f"\n--- [Ход {enemy.name}] ---")
                if hasattr(player, '_dodge_next') and player._dodge_next:
                    print(f" {enemy.name} атакует, но вы уклоняетесь!")
                    delattr(player, '_dodge_next')
                else:
                    player.take_damage(enemy.damage)

        return player.alive and not enemy.is_alive()

    #Заброшенный военный склад
    def military_warehouse_event(self, player):
        print("Вы осторожно заходите на склад. В темноте мелькает тень...")
        print("— Это ловушка! — кричит хриплый голос.")
        print("Из-за ящиков появляется отряд мародёров!")

        enemy = Enemy(
            name="Мародёр-главарь", #имя
            health=80, #здоровье
            damage=20, #урон
            description="Бывший солдат, теперь — бандит. Вооружён автоматом." #описание
        )

        won = self.combat(player, enemy)

        if won:
            print("Вы обыскиваете тело главаря и находите боеприпасы и консервы.")
            if not player.has_artifact("Еда"):
                player.add_artifact(self.all_artifacts["Еда"])

    #Прописываем выбор
    def get_choice(self, prompt, options):
        print(f"\n{prompt}")
        for i, opt in enumerate(options, 1):
            print(f"{i}. {opt}")
        while True:
            try:
                choice = input("Ваш выбор (номер): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(options):
                    return choice
                else:
                    print("Неверный ввод. Попробуйте снова.")
            except KeyboardInterrupt:
                self.ask_to_save()
                sys.exit()

    #Сохранить прогресс или нет
    def ask_to_save(self):
        if self.player.alive and not self.player.found_base:
            save = input("\nХотите сохранить прогресс перед выходом? (да/нет): ").strip().lower()
            if save == "да":
                self.save_game()

    #Сохранение прогресса
    def save_game(self):
        data = {"player": self.player.to_dict()}
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(" Игра сохранена!")
        except Exception as e:
            print(f" Ошибка сохранения: {e}")

    #Загрузка прогресса
    def load_game(self):
        if not os.path.exists(SAVE_FILE):
            print("Нет сохранённой игры.")
            return False
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.player = Player()
            self.player.from_dict(data["player"], self.all_artifacts)
            print(" Прогресс загружен!")
            return True
        except Exception as e:
            print(f" Ошибка загрузки: {e}")
            return False

    #Старт новой игры
    def start_new_game(self):
        print("В мире случился апокалипсис.")
        print("В городах появились разломы земной коры, из которых вылетают дьявольские отродья.")
        print("Они летают и заражают людей. Убить их можно только из специального арбалета.")
        print("Ваш дом разрушен. Запасы еды и воды на исходе.")
        print("В руках у вас старый пистолет — последний подарок отца.")
        print("Ваша цель — найти базу с выжившими людьми. Постарайтесь выжить!\n")

        #Изначальный инвентарь
        self.player.add_artifact(self.all_artifacts["Теплая одежда"])
        self.player.add_artifact(self.all_artifacts["Пистолет"])

    #Ход игры
    def game_loop(self):
        while self.player.alive and not self.player.found_base:
            print(f"\n Здоровье: {self.player.health}")
            print(f" Инвентарь: {self.player.inventory()}")
            choices = [
                "Исследовать перекрёсток",
                "Пойти к радиовышке (если знаете путь)",
                "Проверить карту (если есть)"
            ]
            choice = self.get_choice("Что будете делать?", choices)

            if choice == "1":
                self.enter_location("crossroads")
            elif choice == "2":
                if self.player.has_artifact("Рация") or self.player.has_artifact("Карта выживших"):
                    self.enter_location("radio_tower")
                else:
                    print("Вы не знаете, где радиовышка.")
            elif choice == "3":
                if self.player.has_artifact("Карта выживших"):
                    print("Карта показывает путь к базе на севере.")
                    go = input("Отправиться туда? (да/нет): ").strip().lower()
                    if go == "да":
                        self.enter_location("survivor_base")
                else:
                    print("У вас нет карты.")

            #Случайные встречи — только выживший
            if self.player.alive and not self.player.found_base:
                if random.random() < 0.3:
                    self.meet_survivor(self.player)

            #Редкий разлом
            if random.random() < 0.1 and "rift_zone" not in self.player.visited_locations:
                print("\n Вдалеке раздаётся грохот — открывается новый разлом!")
                self.enter_location("rift_zone")

        print("\n" + "=" * 50)
        if self.player.found_base and self.player.alive:
            print(" ПОБЕДА! Вы нашли базу и спаслись!")
        elif not self.player.alive:
            print(" Вы погибли в этом жестоком мире...")
        else:
            print("Вы продолжаете бродить по руинам... Надежда не потеряна.")

        print(f"\n Посещённые локации: {', '.join(set(self.player.visited_locations))}")
        print(f" Собранные артефакты: {self.player.inventory()}")

    #Старт игры
    def run(self):
        while True:
            print("\n === ПОСТАПОКАЛИПСИС: ВЫЖИВАНИЕ ===")
            if os.path.exists(SAVE_FILE):
                action = input("Выберите:\n1. Новая игра\n2. Загрузить сохранение\n3. Выйти\nВаш выбор: ").strip()
            else:
                action = input("Выберите:\n1. Новая игра\n2. Выйти\nВаш выбор: ").strip()

            if action == "1":
                self.__init__()
                self.start_new_game()
                self.game_loop()
                self.ask_to_save()
            elif action == "2" and os.path.exists(SAVE_FILE):
                if self.load_game():
                    self.game_loop()
                self.ask_to_save()
            elif action == "2" or action == "3":
                print("Спасибо за игру! Возможно, выжившие ещё ждут вас...")
                break
            else:
                print("Неверный выбор.")


if __name__ == "__main__":
    game = Game()
    game.run()
