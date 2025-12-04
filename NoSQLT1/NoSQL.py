from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime

from neo4j_client import Neo4JClient
from user_graph_repository import UserGraphRepository


client = MongoClient("mongodb://localhost:27017/")
db = client["socialdb"]
users = db["users"]
posts = db["posts"]

neo_client = Neo4JClient()
graph_repo = UserGraphRepository(neo_client)

current_user = None


# ============ AUTH ============

def register():
    print("\n=== Реєстрація ===")
    email = input("E-mail: ")
    password = input("Пароль: ")
    first = input("Ім'я: ")
    last = input("Прізвище: ")

    if users.find_one({"email": email}):
        print(" Користувач з таким email вже існує.")
        return

    users.insert_one({
        "email": email,
        "password": password,
        "firstName": first,
        "lastName": last,
        "friends": [],
        "interests": []
    })

    user = users.find_one({"email": email})
    graph_repo.create_user_node(user)

    print(" Реєстрація успішна!")


def login():
    global current_user
    print("\n=== Вхід ===")
    email = input("E-mail: ")
    password = input("Пароль: ")

    user = users.find_one({"email": email, "password": password})
    if user:
        current_user = user
        print(f" Вітаю, {user['firstName']}!")
    else:
        print(" Невірний логін або пароль.")


# ============ POSTS ============

def create_post():
    print("\n=== Новий пост ===")
    text = input("Введіть текст поста: ")

    posts.insert_one({
        "author_id": current_user["_id"],
        "author_name": f"{current_user['firstName']} {current_user['lastName']}",
        "text": text,
        "comments": [],
        "reactions": [],
        "createdAt": datetime.now()
    })

    print(" Пост створено!")


def show_posts():
    print("\n=== Стрічка постів ===")
    for post in posts.find().sort("createdAt", -1):
        print(f"\nID: {post['_id']}")
        print(f"Автор: {post['author_name']}")
        print(f"Текст: {post['text']}")
        print("--------------------------")


def comment_post():
    post_id = input("ID поста: ")
    text = input("Коментар: ")

    posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$push": {
            "comments": {
                "author": current_user['firstName'],
                "text": text,
                "date": datetime.now()
            }
        }}
    )

    print(" Коментар додано.")


def like_post():
    post_id = input("ID поста: ")

    posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$addToSet": {"reactions": {"user": current_user['email'], "type": "like"}}}
    )

    print(" Лайк додано.")


# ============ FRIENDS ============

def add_friend():
    email = input("Email друга: ")
    friend = users.find_one({"email": email})

    if not friend:
        print(" Користувача не знайдено.")
        return

    if friend["_id"] == current_user["_id"]:
        print(" Не можна додати себе.")
        return

    users.update_one(
        {"_id": current_user["_id"]},
        {"$addToSet": {"friends": friend["_id"]}}
    )

    users.update_one(
        {"_id": friend["_id"]},
        {"$addToSet": {"friends": current_user["_id"]}}
    )

    graph_repo.add_friend_edge(current_user["_id"], friend["_id"])

    print(" Друга додано!")


def show_friends():
    print("\n=== Друзі ===")
    user = users.find_one({"_id": current_user["_id"]})
    for fid in user.get("friends", []):
        friend = users.find_one({"_id": fid})
        print(f"- {friend['firstName']} {friend['lastName']}")


# ============ GRAPH PROFILE ============

def view_user_profile():
    if not neo_client.driver:
        print("Neo4J недоступний.")
        return

    email = input("Email користувача: ")
    other = users.find_one({"email": email})

    if not other:
        print("Користувача не знайдено.")
        return

    print(f"\n=== Профіль {other['firstName']} ===")

    try:
        are = graph_repo.are_friends(current_user["_id"], other["_id"])
        print(f" Ми друзі: {'Так' if are else 'Ні'}")

        dist = graph_repo.shortest_distance(current_user["_id"], other["_id"])

        if dist is None:
            print(" Відстань: не знайдено шляху")
        else:
            print(f" Відстань (length of shortest path): {dist}")

    except Exception as e:
        print(" Помилка при запиті:", e)


# ============ MENU ============

def main_menu():
    global current_user

    while True:
        print("\n=== Соціальна мережа ===")

        if current_user is None:
            print("1. Увійти")
            print("2. Зареєструватися")
            print("3. Вихід")
            choice = input("Ваш вибір: ")

            if choice == "1":
                login()
            elif choice == "2":
                register()
            elif choice == "3":
                break

        else:
            print(f"Ви увійшли як: {current_user['firstName']}")
            print("1. Створити пост")
            print("2. Переглянути всі пости")
            print("3. Коментувати")
            print("4. Лайкнути")
            print("5. Додати друга")
            print("6. Переглянути друзів")
            print("7. Переглянути профіль користувача (Neo4J)")
            print("8. Вийти")

            choice = input("Ваш вибір: ")

            if choice == "1": create_post()
            elif choice == "2": show_posts()
            elif choice == "3": comment_post()
            elif choice == "4": like_post()
            elif choice == "5": add_friend()
            elif choice == "6": show_friends()
            elif choice == "7": view_user_profile()
            elif choice == "8": current_user = None


if __name__ == "__main__":
    try:
        main_menu()
    finally:
        if neo_client:
            neo_client.close()
