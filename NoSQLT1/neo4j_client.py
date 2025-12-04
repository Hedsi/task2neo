
from neo4j import GraphDatabase

class Neo4JClient:
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="12345678"):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            print("Neo4J підключено!")
        except Exception as e:
            print("Помилка підключення Neo4J:", e)
            self.driver = None

    def close(self):
        if self.driver:
            self.driver.close()
