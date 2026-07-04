from src.models import PostnatalModel
from src.modules import ModuleBase
from src.modules.postinatal.input import PostnatalInput


class PostnatalService(ModuleBase[PostnatalModel, PostnatalInput, PostnatalInput]):
    pass


PostnatalBase = PostnatalService(PostnatalModel)
