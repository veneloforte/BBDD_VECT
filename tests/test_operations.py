from src.data_prep import normalize_brand, build_product_text


def test_normalize_brand():
    assert normalize_brand("  Samsung ") == "samsung"
    assert normalize_brand(None) == "sin_marca"


def test_build_product_text_omits_empty_fields():
    text = build_product_text({"title": "Monitor", "brand": "Dell", "category": None, "description": ""})
    assert text == "Producto: Monitor | Marca: Dell"
