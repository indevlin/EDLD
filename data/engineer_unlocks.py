"""data/engineer_unlocks.py — what it takes to unlock each engineer.

One entry per engineer, by the name EngineerProgress gives. Each requirement
has a stage and a kind:

  stage  discover  learning of the engineer (an on-foot engineer's referral,
                   handed in at the engineer named in ``at``); met once the
                   engineer appears in EngineerProgress at all
         meet      a ship engineer's invitation; met at Invited or later
         unlock    the hand-in or task that unlocks; met at Unlocked
  kind   mat       a ship material, by its journal name
         onfoot    an on-foot good or data, by its name in the game
         commodity cargo
         credits   credits or vouchers, as text
         task      something to do

A requirement naming several items (``items``) takes ``count`` of them in
any mix. Checked against the game's own text and current community sources;
where sources disagree the lower, current figure stands.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Need:
    stage: str
    kind: str
    text: str
    count: int = 0
    items: tuple[str, ...] = ()
    at: str = ""


@dataclass(frozen=True)
class Engineer:
    name: str
    kind: str                    # ship | onfoot
    system: str
    base: str
    needs: tuple[Need, ...] = field(default_factory=tuple)


def _m(stage, item, count, text):
    return Need(stage, "mat", text, count, (item,))


def _f(stage, items, count, text, at=""):
    return Need(stage, "onfoot", text, count, tuple(items), at)


def _c(stage, item, count):
    return Need(stage, "commodity", f"{count} {item}", count, (item,))


def _t(stage, text):
    return Need(stage, "task", text)


def _cr(stage, text):
    return Need(stage, "credits", text)


_SHIP = (
    Engineer("Felicity Farseer", "ship", "Deciat", "Farseer Inc",
             (_t("meet", "Exploration rank Scout"), _c("unlock", "Meta-Alloys", 1))),
    Engineer("Elvira Martuuk", "ship", "Khun", "Long Sight Base",
             (_t("meet", "Travel 300 ly from your starting system"),
              _c("unlock", "Soontill Relics", 3))),
    Engineer("The Dweller", "ship", "Wyrd", "Black Hide",
             (_t("meet", "Deal with 5 black markets"), _cr("unlock", "500,000 cr"))),
    Engineer("Tod 'The Blaster' McQuinn", "ship", "Wolf 397", "Trophy Camp",
             (_t("meet", "Claim 15 bounty vouchers"),
              _cr("unlock", "100,000 cr of bounty vouchers"))),
    Engineer("Liz Ryder", "ship", "Eurybia", "Demolition Unlimited",
             (_t("meet", "Cordial with Eurybia Blue Mafia"), _c("unlock", "Landmines", 200))),
    Engineer("Juri Ishmaak", "ship", "Giryak", "Pater's Memorial",
             (_t("meet", "Earn 50 combat bonds"),
              _cr("unlock", "100,000 cr of Federal combat bonds"))),
    Engineer("Selene Jean", "ship", "Kuk", "Prospector's Rest",
             (_t("meet", "Mine 500 t of ore"), _c("unlock", "Painite", 10))),
    Engineer("Hera Tani", "ship", "Kuwemaki", "The Jet's Hole",
             (_t("meet", "Imperial Navy rank Outsider"), _c("unlock", "Kamitra Cigars", 50))),
    Engineer("Lei Cheung", "ship", "Laksak", "Trader's Rest",
             (_t("meet", "Trade at 50 markets"), _c("unlock", "Gold", 200))),
    Engineer("Marco Qwent", "ship", "Sirius", "Qwent Research Base",
             (_t("meet", "Invitation from Sirius Corporation"),
              _c("unlock", "Modular Terminals", 25))),
    Engineer("Zacariah Nemo", "ship", "Yoru", "Nemo Cyber Party Base",
             (_t("meet", "Invitation from the Party of Yoru"),
              _c("unlock", "Xihe Companions", 25))),
    Engineer("The Sarge", "ship", "Beta-3 Tucani", "The Beach",
             (_t("meet", "Federal Navy rank Midshipman"),
              _m("unlock", "shieldpatternanalysis", 50, "50 Aberrant Shield Pattern Analysis"))),
    Engineer("Colonel Bris Dekker", "ship", "Sol", "Dekker's Yard",
             (_t("meet", "Friendly with the Federation"),
              _cr("unlock", "1,000,000 cr of Federal combat bonds"))),
    Engineer("Didi Vatermann", "ship", "Leesti", "Vatermann LLC",
             (_t("meet", "Trade rank Merchant"), _c("unlock", "Lavian Brandy", 50))),
    Engineer("Bill Turner", "ship", "Alioth", "Turner Metallics Inc",
             (_t("meet", "Friendly with the Alliance"), _c("unlock", "Bromellite", 50))),
    Engineer("Broo Tarquin", "ship", "Muang", "Broo's Legacy",
             (_t("meet", "Combat rank Competent"), _c("unlock", "Fujin Tea", 50))),
    Engineer("Tiana Fortune", "ship", "Achenar", "Fortune's Loss",
             (_t("meet", "Friendly with the Empire"),
              _m("unlock", "decodedemissiondata", 50, "50 Decoded Emission Data"))),
    Engineer("Ram Tah", "ship", "Meene", "Phoenix Base",
             (_t("meet", "Exploration rank Surveyor"),
              _m("unlock", "scandatabanks", 50, "50 Classified Scan Databanks"))),
    Engineer("Professor Palin", "ship", "Arque", "Abel Laboratory",
             (_t("meet", "Travel 5,000 ly from your starting system"),
              _m("unlock", "unknownenergysource", 25, "25 Sensor Fragments"))),
    Engineer("Lori Jameson", "ship", "Shinrarta Dezhra", "Jameson Base",
             (_t("meet", "Combat rank Dangerous"), _c("unlock", "Kongga Ale", 25))),
    Engineer("Chloe Sedesi", "ship", "Shenve", "Cinder Dock",
             (_t("meet", "Travel 5,000 ly from your starting system"),
              _m("unlock", "unknownenergysource", 25, "25 Sensor Fragments"))),
    Engineer("Petra Olmanova", "ship", "Asura", "Sanctuary",
             (_t("meet", "Combat rank Expert"), _c("unlock", "Progenitor Cells", 200))),
    Engineer("Mel Brandon", "ship", "Luchtaine", "The Brig",
             (_t("meet", "Invitation from the Colonia Council"),
              _cr("unlock", "100,000 cr of bounty vouchers"))),
    Engineer("Etienne Dorn", "ship", "Los", "Kraken's Retreat",
             (_t("meet", "Trade rank Dealer"), _c("unlock", "Occupied Escape Pods", 25))),
    Engineer("Marsha Hicks", "ship", "Tir", "The Watchtower",
             (_t("meet", "Exploration rank Surveyor"),
              _c("unlock", "Osmium (mined yourself)", 10))),
)

_ENTERTAINMENT = ("Classic Entertainment", "Multimedia Entertainment", "Cat Media")
_GENETIC = ("Biological Sample", "Employee Genetic Data", "Genetic Research")
_RECIPES = ("Culinary Recipes", "Cocktail Recipes")

_ONFOOT = (
    Engineer("Domino Green", "onfoot", "Orishis", "The Jackrabbit",
             (_t("unlock", "Travel 100 ly in Apex shuttles"),)),
    Engineer("Kit Fowler", "onfoot", "Capoya", "The Last Call",
             (_f("discover", ("Push",), 5, "5 Push for Domino Green", "Domino Green"),
              _f("unlock", ("Opinion Polls",), 5, "Sell 5 Opinion Polls to bartenders"))),
    Engineer("Yarden Bond", "onfoot", "Bayan", "Salamander Bank",
             (_f("discover", ("Surveillance Equipment",), 5,
                 "5 Surveillance Equipment for Kit Fowler", "Kit Fowler"),
              _f("unlock", ("Smear Campaign Plans",), 5,
                 "Sell 5 Smear Campaign Plans to bartenders"))),
    Engineer("Hero Ferrari", "onfoot", "Siris", "Nevermore Terrace",
             (_t("unlock", "Complete 10 low threat conflict zones on foot"),)),
    Engineer("Wellington Beck", "onfoot", "Jolapa", "Beck Facility",
             (_f("discover", ("Settlement Defence Plans",), 5,
                 "5 Settlement Defence Plans for Hero Ferrari", "Hero Ferrari"),
              _f("unlock", _ENTERTAINMENT, 15,
                 "Sell 15 Classic Entertainment, Multimedia Entertainment or Cat Media "
                 "to bartenders"))),
    Engineer("Uma Laszlo", "onfoot", "Xuane", "Laszlo's Resolve",
             (_f("discover", ("Insight Entertainment Suite",), 5,
                 "5 InSight Entertainment Suites for Wellington Beck", "Wellington Beck"),
              _t("unlock", "Unfriendly or worse with Sirius Corporation "
                           "(unlock Marco Qwent first)"))),
    Engineer("Jude Navarro", "onfoot", "Aurai", "Marshall's Drift",
             (_t("unlock", "Complete 10 Restore or Reactivation missions on foot"),)),
    Engineer("Terra Velasquez", "onfoot", "Shou Xing", "Rascal's Choice",
             (_f("discover", ("Genetic Repair Meds",), 5,
                 "5 Genetic Repair Meds for Jude Navarro", "Jude Navarro"),
              _t("unlock", "Complete 6 Covert Heist or Covert Theft missions on foot"))),
    Engineer("Oden Geiger", "onfoot", "Candiaei", "Ankh's Promise",
             (_f("discover", ("Financial Projections",), 15,
                 "15 Financial Projections for Terra Velasquez", "Terra Velasquez"),
              _f("unlock", _GENETIC, 20,
                 "Sell 20 Biological Sample, Employee Genetic Data or Genetic Research "
                 "to bartenders"))),
    Engineer("Baltanos", "onfoot", "Deriso", "The Divine Apparatus",
             (_t("unlock", "Friendly with the Colonia Council"),)),
    Engineer("Eleanor Bresa", "onfoot", "Desy", "Bresa Modifications",
             (_t("unlock", "Visit 5 settlements in the Colonia system"),)),
    Engineer("Rosa Dayette", "onfoot", "Kojeara", "Rosa's Shop",
             (_f("unlock", _RECIPES, 10,
                 "Sell 10 Culinary or Cocktail Recipes to bartenders in Colonia"),)),
    Engineer("Yi Shen", "onfoot", "Einheriar", "Eidolon Hold",
             (_f("unlock", ("Faction Associates",), 10, "10 Faction Associates for Baltanos",
                 "Baltanos"),
              _f("unlock", ("Digital Designs",), 10, "10 Digital Designs for Eleanor Bresa",
                 "Eleanor Bresa"),
              _f("unlock", ("Manufacturing Instructions",), 10,
                 "10 Manufacturing Instructions for Rosa Dayette", "Rosa Dayette"))),
)

ENGINEERS: dict[str, Engineer] = {e.name: e for e in _SHIP + _ONFOOT}
