class UserGraphRepository:
    def __init__(self, client):
        self.client = client

    def create_user_node(self, user):
        if not self.client.driver:
            return
        with self.client.driver.session() as session:
            session.run("""
                MERGE (u:User {id: $id})
                SET u.name = $name
            """, id=str(user["_id"]), name=user["firstName"])

    def add_friend_edge(self, user_id, friend_id):
        if not self.client.driver:
            return
        with self.client.driver.session() as session:
            session.run("""
                MATCH (a:User {id: $a}), (b:User {id: $b})
                MERGE (a)-[:FRIENDS]->(b)
                MERGE (b)-[:FRIENDS]->(a)
            """, a=str(user_id), b=str(friend_id))

    def are_friends(self, user_id, other_id):
        if not self.client.driver:
            return None

        with self.client.driver.session() as session:
            result = session.run("""
                MATCH (a:User {id:$a})-[:FRIENDS]-(b:User {id:$b})
                RETURN COUNT(*) > 0 AS friends
            """, a=str(user_id), b=str(other_id)).single()

            return result["friends"]

    def shortest_distance(self, user_id, other_id):
        if not self.client.driver:
            return None

        with self.client.driver.session() as session:
            result = session.run("""
                MATCH (a:User {id:$a}), (b:User {id:$b})
                MATCH p = shortestPath((a)-[:FRIENDS*]-(b))
                RETURN length(p) AS dist
            """, a=str(user_id), b=str(other_id)).single()

            return result["dist"]
