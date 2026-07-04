from typing import Optional

import strawberry



@strawberry.type(description="PostnatalModelNode")
class PostnatalNode:
    guid: str
    mother_full_name: str
    is_mother_hiv_tested: bool
    is_mother_pp_tested: bool
    is_given_deworming_medication: bool
