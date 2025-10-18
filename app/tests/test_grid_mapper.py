from app.core.grid_mapper import GridMapper
def test_mapping_white_bottom():
    gm = GridMapper((100,200,800,800), "white-bottom")
    e4 = gm.square_center("e4")
    d5 = gm.square_center("d5")
    assert isinstance(e4, tuple) and len(e4)==2
    assert isinstance(d5, tuple) and len(d5)==2
