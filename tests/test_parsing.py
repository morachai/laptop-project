# -*- coding: utf-8 -*-
"""Tests des fonctions de parsing (lancer : python -m pytest tests/ ou python tests/test_parsing.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import laptops_lib as L  # noqa: E402


def test_number():
    assert L.to_number("13 999,00 MAD") == 13999.0
    assert L.to_number("1.299,50") == 1299.5
    assert L.to_number("N/A") is None


def test_ram_storage_screen():
    assert L.parse_ram("16 Go DDR4") == (16.0, "DDR4")
    assert L.parse_storage("512Go SSD + 1To HDD") == 1536.0
    assert L.parse_storage("1 To") == 1024.0
    assert L.parse_screen('14″ FHD (1920×1080)') == (14.0, 1920 * 1080 / 1e6)
    assert L.parse_screen('15.6" FHD')[0] == 15.6
    assert L.parse_hz("165Hz") == 165.0
    assert L.parse_months("1 an") == 12 and L.parse_months("3 mois") == 3


def test_cpu_gpu_brand():
    c = L.parse_cpu("Intel Core i5-1145G7")
    assert (c["cpu_tier"], c["cpu_generation"]) == (3.0, 11.0)
    assert L.parse_cpu("Intel Core i7-13620H")["cpu_generation"] == 13.0
    assert L.parse_cpu("Intel Core Ultra 7 255H")["cpu_generation"] == 15.0
    assert L.parse_cpu("i9-14900HX")["cpu_tier"] == 5.0
    assert L.parse_cpu("AMD Ryzen 7 7735HS")["cpu_generation"] == 7.0
    assert L.parse_cpu("Apple M3 Pro")["cpu_tier"] == 5.0
    assert L.parse_gpu("NVIDIA GeForce RTX 4060 8Go") == (True, 8.0)
    assert L.parse_gpu("Intel Iris Xe Graphics") == (False, 0.0)
    assert L.norm_brand("Hewlett-Packard EliteBook") == "HP"
    assert L.norm_brand("x", "hp") == "HP"
    assert L.norm_condition("Utilisé") == "Occasion"


if __name__ == "__main__":
    test_number(); test_ram_storage_screen(); test_cpu_gpu_brand()
    print("Tous les tests passent.")


def test_cpu_real_labels():
    """Libellés réels vus sur Ultrapc le 2026-12-20."""
    assert L.parse_cpu("AMD Ryzen 5 7535HS (Hexa Core 3.3 GHz)")["cpu_marque"] == "AMD"
    assert L.parse_cpu("Intel Core i7\u201113650HX (6 Performance\u2011Cores)")["cpu_generation"] == 13.0
    assert L.parse_cpu("ULTRA 7-258V")["cpu_tier"] == 4.0
    assert L.parse_cpu("Intel Ultra 9-275HX")["cpu_generation"] == 15.0
    assert L.parse_cpu("Intel Core 9-270H")["cpu_tier"] == 5.0
    assert L.parse_cpu("AMD R7 6800H")["cpu_generation"] == 6.0
    assert L.parse_cpu("AMD Ryzen AI 9 HX 370")["cpu_generation"] == 9.0
    assert L.parse_cpu("Intel Core M5-6Y57")["cpu_marque"] == "Intel"
    assert L.parse_cpu("Apple M3")["cpu_marque"] == "Apple"
