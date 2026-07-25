SIGNAL_KIND_PERSON_VIEWPOINT = "person_viewpoint"


def signal_kind_for_source_type(source_type: str) -> str:
    source_type = source_type.strip().lower()
    if source_type == "research_validation":
        return "research_validation"
    if source_type == "community_discussion":
        return "community_signal"
    if source_type == "media_analysis":
        return "media_interpretation"
    if source_type == "policy_media":
        return "policy_context"
    if source_type == "official_statement":
        return "official_statement"
    return SIGNAL_KIND_PERSON_VIEWPOINT
