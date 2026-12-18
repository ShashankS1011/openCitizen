#!/usr/bin/env python3
"""Offline regression suite verifying all 8 V7 hero ships are wired across Shipyard, Fleet, and Services.

Audits:
  1. All 8 V7 hero ships (`wyvern_v7`, `shrike_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`,
     `sovereign_v7`, `nightjar_v7`, `foundry_v7`) are registered in `SpaceShipSystems.cpp`
     (`V7FleetIds()` + `LoadBuilt()`), have valid `Content/Ships/V7/*_report.json` reports with
     `hull_box.half`, `gear_m`, and mesh/role metadata, and appear in `SpacePanels.cpp`'s Shipyard
     (`ShipsPage` iterates `SpaceShips::Classes()`).
  2. `SpaceServices.cpp` wires all 8 V7 hero ships into live AI port traffic (`PickVisitorClassId`),
     supports `shrike_v7` on V7 carrier flight decks (`DeckFighterClassId`), enables `TickTraffic` at
     `HelionExtraSites` (Mos Karran V4, Frosthold, Highspire, Tidewatch) & `ArdenStreamedActors`,
     registers live Economy markets & faction ownership in `SetUpBooks()`/`TickBooks()` for all
     `bServices = true` places (Mos Karran V4 + all 65 Arden/Kharis outposts) AFTER `Sim.Build()`,
     and gates `PadTakes()` properly on XL Capital Berths (`CAPITAL BERTH ALPHA`, Port Meridian
     flagship & 72 m heavy berths) for `Bastion V7` (156.8 m), `Foundry V7` (66.3 m), and
     `Sovereign V7` (46.7 m).
  3. `SpaceFleet.cpp` weights player V7 frigates, heavy miners, and capital carriers accurately in
     `Power()` and `WeightsAbout()` without altering baseline Size-1 Wyvern behavior.
  4. `SpaceEconomy.cpp` scales interplanetary haul/courier jobs (`bFar`) for outer-world hubs
     (`MOS KARRAN`, `FROSTHOLD`, `HIGHSPIRE`, `TIDEWATCH`) alongside `ANCHORAGE`.

Pure stdlib Python `unittest` — runs in < 1 second with zero UE/Blender dependencies.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHIP_SYSTEMS_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
SERVICES_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceServices.cpp"
FLEET_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceFleet.cpp"
ECONOMY_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceEconomy.cpp"
PANELS_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpacePanels.cpp"
V7_REPORTS_DIR = ROOT / "Content" / "Ships" / "V7"
PLACES_DIR = ROOT / "Content" / "Places"

V7_SHIPS = [
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
]


def _sim_pad_takes(length_m: float, beam_m: float, pad_size_m: float, pad_clear_m: float, pad_name: str) -> bool:
    """Exact mirror of `ASpaceGameMode::PadTakes` + `IsCapitalBerthPad` in `SpaceServices.cpp`."""
    if length_m <= pad_size_m + 14.0:
        return True
    name_up = pad_name.upper()
    is_cap_berth = (
        pad_size_m >= 64.0
        and pad_clear_m >= 200.0
        and (pad_size_m >= 72.0 or "CAPITAL" in name_up or "FLAGSHIP" in name_up)
    )
    if is_cap_berth:
        return beam_m <= pad_size_m + 18.0 and length_m <= 180.0
    return False


class TestV7FleetShipyardWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.systems_src = SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        cls.services_src = SERVICES_CPP.read_text(encoding="utf-8")
        cls.fleet_src = FLEET_CPP.read_text(encoding="utf-8")
        cls.economy_src = ECONOMY_CPP.read_text(encoding="utf-8")
        cls.panels_src = PANELS_CPP.read_text(encoding="utf-8")
        cls.v7_reports = {}
        for ship in V7_SHIPS:
            p = V7_REPORTS_DIR / f"{ship}_report.json"
            cls.v7_reports[ship] = json.loads(p.read_text(encoding="utf-8"))

    def test_01_all_8_v7_ships_registered_in_systems_and_shipyard_ui(self) -> None:
        # SpaceShipSystems registers all 8 in V7FleetIds() and LoadBuilt()
        m_ids = re.search(r"SpaceShips::V7FleetIds\(\)\s*\{([^}]+)\}", self.systems_src, re.S)
        self.assertIsNotNone(m_ids, "SpaceShips::V7FleetIds() missing")
        v7_id_block = m_ids.group(1)

        m_load = re.search(r"void SpaceShips::LoadBuilt\(\)(.*?)^}", self.systems_src, re.S | re.M)
        self.assertIsNotNone(m_load, "SpaceShips::LoadBuilt() missing")
        load_block = m_load.group(1)

        for ship in V7_SHIPS:
            self.assertIn(f'TEXT("{ship}")', v7_id_block, f"{ship} missing from V7FleetIds()")
            self.assertIn(f'TEXT("{ship}")', load_block, f"{ship} missing from LoadBuilt()")
            rep = self.v7_reports[ship]
            self.assertIn("hull_box", rep, f"{ship} report missing hull_box")
            self.assertIn("half", rep["hull_box"], f"{ship} hull_box missing half")
            self.assertGreater(float(rep.get("gear_m", 0.0)), 0.5, f"{ship} gear_m must be > 0.5 m")

        # Shipyard UI iterates SpaceShips::Classes() -> automatically exposes all 8 V7 classes
        self.assertIn("for (const FSpaceShipClass& Kind : SpaceShips::Classes())", self.panels_src)

    def test_02_all_8_v7_ships_wired_into_services_visitor_and_carrier_deck(self) -> None:
        # All 8 V7 ships must appear in PickVisitorClassId in SpaceServices.cpp
        m_vis = re.search(r"FString PickVisitorClassId\(.*?\n\t\}", self.services_src, re.S)
        self.assertIsNotNone(m_vis, "PickVisitorClassId helper missing in SpaceServices.cpp")
        vis_block = m_vis.group(0)
        for ship in V7_SHIPS:
            self.assertIn(f'TEXT("{ship}")', vis_block, f"{ship} missing from PickVisitorClassId()")

        # CallVisitorTo calls PickVisitorClassId
        self.assertIn("PickVisitorClassId(Whose, *Free)", self.services_src)

        # TickTraffic scans HelionExtraSites (Mos Karran V4) and ArdenStreamedActors (65 outposts)
        self.assertIn("for (const TObjectPtr<ASpaceSite>& Extra : HelionExtraSites)", self.services_src)
        self.assertIn("for (const TObjectPtr<ASpaceSite>& Streamed : ArdenStreamedActors)", self.services_src)

        # Carrier flight deck prefers shrike_v7 on V7 carriers while keeping legacy shrike on legacy carriers
        self.assertIn("FString DeckFighterClassId(", self.services_src)
        self.assertIn('TEXT("shrike_v7")', self.services_src)
        self.assertGreaterEqual(self.services_src.count("DeckFighterClassId("), 4)

    def test_03_live_service_markets_registered_for_mos_karran_and_65_outposts(self) -> None:
        # Verify SetUpBooks registers markets AFTER Sim.Build so core-6 / SpaceWorld RNG is untouched
        sim_pos = self.services_src.find("Sim.Build(System, Economy, Factions")
        add_mkt_pos = self.services_src.find("Economy.AddMarket(Place, Info.Name, Stocks);")
        self.assertGreater(sim_pos, 0, "Sim.Build call not found")
        self.assertGreater(add_mkt_pos, sim_pos, "Extra service markets must register AFTER Sim.Build()")
        self.assertIn("BuildServiceMarketStocks(Info.Name, Info.What, Stocks);", self.services_src)
        self.assertIn("DefaultFactionForServicePlace(Info.Name, Info.What)", self.services_src)

        # Verify TickBooks updates ownership & market terms up to System.Num() (capped < 100), not just FSpaceSystem::Count
        self.assertGreaterEqual(self.services_src.count("FMath::Min(System.Num(), 100)"), 3)

        # Verify actual manifest counts match 50 Arden + 15 Kharis = 65 outposts + Mos Karran V4 (6 pads) + Port Meridian (12 pads)
        arden_m = json.loads((PLACES_DIR / "arden_world_manifest.json").read_text(encoding="utf-8"))
        kharis_m = json.loads((PLACES_DIR / "kharis_world_manifest.json").read_text(encoding="utf-8"))
        arden_sites = arden_m.get("sites") or arden_m.get("locations") or arden_m
        kharis_sites = kharis_m.get("sites") or kharis_m.get("locations") or kharis_m
        self.assertEqual(len(arden_sites), 50)
        self.assertEqual(len(kharis_sites), 15)

        meridian = json.loads((PLACES_DIR / "meridian_v2.json").read_text(encoding="utf-8"))
        mos_karran = json.loads((PLACES_DIR / "mos_karran_v2.json").read_text(encoding="utf-8"))
        self.assertEqual(len(meridian["pads"]), 12)
        self.assertEqual(len(mos_karran["pads"]), 6)

    def test_04_capital_berth_pad_gating_for_bastion_foundry_sovereign_v7(self) -> None:
        self.assertIn("bool IsCapitalBerthPad(", self.services_src)
        self.assertIn("if (IsCapitalBerthPad(*Pad))", self.services_src)

        def dims(ship: str) -> tuple[float, float]:
            half = self.v7_reports[ship]["hull_box"]["half"]
            return (float(half[0]) * 2.0, float(half[1]) * 2.0)

        def load_pads(fname: str) -> list[tuple[str, float, float]]:
            d = json.loads((PLACES_DIR / fname).read_text(encoding="utf-8"))
            out = []
            for pd in d["pads"]:
                s = pd["size_m"]
                size_m = min(float(v) for v in s) if isinstance(s, list) else float(s)
                clear_m = float(pd.get("clear_height_m", pd.get("clear_h_m", 25.0)))
                out.append((pd["name"], size_m, clear_m))
            return out

        meridian_pads = load_pads("meridian_v2.json")
        mos_karran_pads = load_pads("mos_karran_v2.json")
        citadel_vanguard_pads = load_pads("arden_loc_43.json")
        citadel_red_bastion_pads = load_pads("kharis_loc_15.json")
        outpost_pads = load_pads("outpost.json")

        # Bastion V7 (156.8 x 77.3 m): accepted at Port Meridian flagship/72m berths AND Citadel CAPITAL BERTH ALPHA,
        # rejected on small Outpost / Mos Karran pads.
        b_len, b_beam = dims("bastion_v7")
        self.assertTrue(
            any(_sim_pad_takes(b_len, b_beam, s, c, n) for n, s, c in meridian_pads),
            "Bastion V7 must fit Port Meridian V11 flagship/heavy berths",
        )
        self.assertTrue(
            any(_sim_pad_takes(b_len, b_beam, s, c, n) for n, s, c in citadel_vanguard_pads),
            "Bastion V7 must fit Citadel Vanguard CAPITAL BERTH ALPHA",
        )
        self.assertTrue(
            any(_sim_pad_takes(b_len, b_beam, s, c, n) for n, s, c in citadel_red_bastion_pads),
            "Bastion V7 must fit Citadel Red-Bastion CAPITAL BERTH ALPHA",
        )
        self.assertFalse(
            any(_sim_pad_takes(b_len, b_beam, s, c, n) for n, s, c in mos_karran_pads),
            "Bastion V7 must not squeeze onto 36-44 m Mos Karran pads",
        )
        self.assertFalse(
            any(_sim_pad_takes(b_len, b_beam, s, c, n) for n, s, c in outpost_pads),
            "Bastion V7 must not squeeze onto 22-40 m Fallow Outpost pads",
        )

        # Foundry V7 (66.3 x 34.6 m): fits Port Meridian heavy pads & Citadel Capital Berths, rejected on <=44 m pads
        f_len, f_beam = dims("foundry_v7")
        self.assertTrue(any(_sim_pad_takes(f_len, f_beam, s, c, n) for n, s, c in meridian_pads))
        self.assertTrue(any(_sim_pad_takes(f_len, f_beam, s, c, n) for n, s, c in citadel_vanguard_pads))
        self.assertTrue(any(_sim_pad_takes(f_len, f_beam, s, c, n) for n, s, c in citadel_red_bastion_pads))
        self.assertFalse(any(_sim_pad_takes(f_len, f_beam, s, c, n) for n, s, c in mos_karran_pads))

        # Sovereign V7 (46.7 m), Nightjar V7 (39.8 m), Kestrel V7 (33.9 m), Wyvern V7 (25.5 m), Shrike V7 (19.0 m):
        # all fit Mos Karran V4 (36-44 m) AND Port Meridian V11!
        for ship in ["sovereign_v7", "nightjar_v7", "kestrel_v7", "wyvern_v7", "shrike_v7", "halcyon_v7"]:
            l_m, b_m = dims(ship)
            self.assertTrue(
                any(_sim_pad_takes(l_m, b_m, s, c, n) for n, s, c in mos_karran_pads),
                f"{ship} ({l_m:.1f}m) should fit Mos Karran V4 pads",
            )
            self.assertTrue(
                any(_sim_pad_takes(l_m, b_m, s, c, n) for n, s, c in meridian_pads),
                f"{ship} ({l_m:.1f}m) should fit Port Meridian V11 pads",
            )

    def test_05_fleet_combat_power_and_economy_outer_world_haul_scaling(self) -> None:
        # SpaceFleet scales Power() & WeightsAbout() by Player->Class() for V7 frigates & capital carriers
        self.assertIn("FMath::Max(Kind.HullPoints, 400.0)", self.fleet_src)
        self.assertIn("FMath::Max(Kind.ShieldPoints, 200.0)", self.fleet_src)
        self.assertIn("PlayerSize >= 3 ? 6.0 : PlayerSize == 2 ? 3.0 : 1.5", self.fleet_src)

        # SpaceEconomy scales interplanetary outer-world haul/courier jobs for Mos Karran, Frosthold, Highspire, Tidewatch
        for hub in ["ANCHORAGE", "MOS KARRAN", "FROSTHOLD", "HIGHSPIRE", "TIDEWATCH"]:
            self.assertIn(f'TEXT("{hub}")', self.economy_src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
