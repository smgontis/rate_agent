def test_graph_compiles_without_review_ready_node():
    """Graph must not contain review_ready_node."""
    from src.agent.graph import builder
    assert "review_ready_node" not in builder.nodes
    assert "approval_hitl_node" in builder.nodes
    assert "plan_generation_node" in builder.nodes
    assert "start_over_node" in builder.nodes

def test_graph_has_no_review_ready_import():
    """review_ready_node must not exist on the export module."""
    import src.agent.nodes.export as export_mod
    assert not hasattr(export_mod, "review_ready_node")
