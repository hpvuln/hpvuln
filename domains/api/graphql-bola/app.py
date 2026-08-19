import os
from flask import Flask
from flask_graphql import GraphQLView
import graphene

FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")
try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

users_db = {
    1: {"id": 1, "username": "admin", "email": "admin@hpvuln.in", "privateNote": FLAG},
    2: {"id": 2, "username": "user1", "email": "user1@hpvuln.in", "privateNote": "Nothing here"}
}

class UserType(graphene.ObjectType):
    id = graphene.Int()
    username = graphene.String()
    email = graphene.String()
    privateNote = graphene.String()

class Query(graphene.ObjectType):
    user = graphene.Field(UserType, id=graphene.Int())

    def resolve_user(self, info, id):
        user = users_db.get(id)
        if user:
            return UserType(id=user['id'], username=user['username'], email=user['email'], privateNote=user['privateNote'])
        return None

schema = graphene.Schema(query=Query)
app = Flask(__name__)

app.add_url_rule('/graphql', view_func=GraphQLView.as_view('graphql', schema=schema, graphiql=True))

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
