from fastapi import FastAPI
from strawberry.asgi import GraphQL
from strawberry.fastapi import GraphQLRouter
import strawberry

from src.setup.grapql_schema import QuerySchema, MutationSchema
from src.setup.loging import configure_logger
from src.setup.security import get_auth_context
from src.setup.setting import settings


class StartApp(FastAPI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.logger = configure_logger(settings.PROJECT_NAME)
        self.logger.info("StartApp initialized")

        self.start_graphql()

    def start_graphql(self):
        self.log_incoming_message("Config GraphQL Server")
        schema = strawberry.Schema(QuerySchema, mutation=MutationSchema)

        graphql_app = GraphQLRouter(
            schema,
            context_getter=get_auth_context,
            graphql_ide="graphiql" if settings.DEBUG_MODE else None,
        )

        self.include_router(graphql_app, prefix="/graphql", tags=["graphql"], include_in_schema=False)
        gui_app = GraphQL(schema=schema)
        self.add_route("/gui", gui_app, methods=["GET"])
        self.log_incoming_message("GraphQL server started")

    def log_incoming_message(self, message):
        self.logger.info(f"** {message} **")
