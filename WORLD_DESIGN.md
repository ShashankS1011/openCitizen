# The world: design

How the game's universe is meant to work at scale: a galaxy of star systems with a galactic government, member and
independent worlds, corporations, guilds and pirates, an economy in which every tonne and every ship is made and
carried by someone, and a full-detail simulation only where the player is. The code lives in
`Source/SpaceGame/Public|Private/SpaceWorld.*` (simulation) and `SpaceWorldPanels.cpp` (its pages); its checks are
`Source/SpaceGame/Private/Tests/SpaceWorldTest.cpp`.

## What was learnt from games that have done parts of this

| Game | What it does | What we take |
|---|---|---|
| Star Citizen (Quanta / StarSim design) | The economy is a network of **nodes** that take goods in and give goods out; production = workers × equipment × materials on hand; a planet can be one big node; shortages, regular lanes and emergencies **generate missions**; lightweight agents with needs and jobs, no geometry. | Settlements are nodes with works; output scales with people, prosperity and inputs; missions are made from the world's own shortages, lanes and troubles. |
| X4: Foundations | **Everything is manufactured**, ships and stations included; factions decide which factories and ships to build from what they lack; war is the great drain; a ship destroyed never delivers its cargo. | A chain from raw to refined to components to shipyards; navies are built from produced ships; lost cargo is lost. |
| Distant Worlds 2 | A **state** economy (what a government decides) and a **private** economy (freighters, miners, passenger lines) that pays its own way; spaceports are distribution hubs. | Governments tax, license and order; corporations and free traders run the haulage and mining at a profit. |
| Elite Dangerous (background simulation) | Each system has **several factions sharing 100% influence**; whoever holds the main station controls the system; factions have **states** (boom, bust, famine, war, civil war, election, expansion, retreat, lockdown, outbreak); a faction strong enough **expands** into nearby systems; processed in **ticks**. | Influence per faction per system; states that change markets and security; expansion along the lanes; a daily tick for the slow politics. |
| Mount & Blade: Bannerlord | Kingdoms of **clans** holding fiefs; NPC lords follow the same rules as the player; caravans trade for profit; workshops. | Realms are made of houses/lords holding places; lords raise fleets, besiege, are captured and ransomed, defect; everyone plays by the same rules. |
| Simulation level of detail (Kingdom Come, Bellwright, academic work) | Full simulation near the player, abstract simulation far away, events linking the two; the far simulation does not know it is abstract. | **Helion** (the system the player flies in) runs in full detail: fleets fly real lanes and are shown as ships. Every other system runs as nodes and lane hops, at the same rules, a few times cheaper. |

## Scale

- **Galaxy**: some 40–60 star systems in 6 sectors, joined by **hyperlanes** (a ship goes system to system along them).
  Generated from a seed; the player's own system, Helion, is one of them. Only Helion has art and is flown in for now;
  the rest are real in the simulation and can be given art later without changing how the world works.
- **Systems** hold 1–5 places: worlds (capital, industrial, agricultural, mining), stations, outposts, shipyards, rock
  fields. Core sectors are rich and crowded; the frontier is thin and lawless.

## Who has power

- **The galactic government** (the Commonwealth): rules the core sectors directly through governors and admirals,
  and the member worlds indirectly. It collects tribute, keeps a navy, and fights rebels and pirates.
- **Member states**: planetary governments that run their own worlds and owe the Commonwealth tribute and levies;
  they can grow discontent and secede.
- **Independent states**: outside the Commonwealth, sometimes allied with it, sometimes its rivals.
- **Corporations**: own works and **shipyards** across many systems; they sell ships to whoever pays; three or so
  great shipbuilders build everything from fighters to **capital ships**.
- **Guilds**: regional trades (miners, haulers) with local influence and their own stations.
- **Pirate clans**: hold lawless systems on the frontier, prey on the lanes nearby, sell what they take.
- In Helion the five factions already in the game are the local layer: the Arden Concord is a member state of the
  Commonwealth, the Combine a corporation, the Freeholders independent settlers, the Ringers' Guild a guild, the Red
  Kites a pirate clan.

Each system keeps **influence** for every faction present (summing to 100%), as in Elite: what is done there for or
against a faction moves it. The faction holding the system's main place controls it.

## The economy

- **Goods** run in a chain: raw (ore, water ice, gas, lumenite, produce) → refined (alloys, fuel cells, electronics,
  medicine) → **components** (hull plating, drive assemblies, ordnance) → **ships**. Consumer goods (produce,
  medicine, machinery, luxuries) are used up by people.
- **Places are nodes**: people who need things, and works that turn inputs into outputs at a rate set by the
  workers, how well off the place is, and whether the inputs are there. Full warehouses stop their works.
- **Every tonne is carried**: haulers (corporate and free) buy where a thing is cheap and sell where it is dear;
  miners dig fields down; a realm's own haulers see first to its own places going short; places going short pay
  over the odds. Cargo lost on the way never arrives.
- **Ships are built**: navies and companies place orders at shipyards; a yard builds them from components hauled
  in; capital ships take days of deliveries. Losses at war are made good only as fast as the chain can supply.

## The politics

- A daily **tick** for the slow things: taxes and tribute, influence, states (boom, bust, famine, unrest, war),
  declarations of war and peace, investment, expansion, secession.
- **Lords and officers** (governors, admirals, captains, chief executives, pirate chiefs) have traits (honour,
  valour, greed), loyalty to their ruler, an opinion of the player; they raise fleets, besiege, are taken and
  ransomed, are given or passed over for places, and defect.

## Missions

Made from the world, never from a random table: carry relief to a place in famine, escort a convoy on a dangerous
lane, deliver components a yard is waiting on, break a blockade, hunt a pirate captain who is really out there,
carry a peace offer, ransom a lord who is really held.

## Detail where the player is

- **The system the player is in** (Helion, or any other they have flown to): every fleet has a position on a lane;
  those within sight of the player are put up as ships, fought and destroyed for real, and what happens to them goes
  back into the world. Work made from the world (relief, bounties, a movement's runs, a lord's favours) is posted on
  the boards of Helion and of the system the player is in.
- **Elsewhere**: the same fleets, places and rules, moved hop by hop along the hyperlanes with no positions finer
  than "on the lane from A to B".
- Arrivals come in at a system's gate for the lane they came by; departures leave by it.

## Ships that talk (added 2026-11-24)

The ships she meets out in the lanes deal with her by who they are and how the odds stand, before any shot is fired:

- **Raiders after her goods** hold off on her quarter and hail her: a share of her goods, or a fight. She pays, refuses
  or warns them off; plainly too strong for them, she is not hailed at all (they sheer off). Beaten in a fight with
  them, she is offered terms once: the whole hold for her life. (`SpaceShakedown.cpp`)
- **Lawful patrols** may stop her to search her hold: the likelier the more their people suspect her. She lets them
  search, bribes them or refuses (and fights). (`SpaceInspection.cpp`)
- **She hails them** (X, a ship locked): their news, where a hauler is bound; a hauler told to put its cargo out to her
  weighs her strength against his own and his people's near him. Paid, the goods come off what his fleet carries in
  the world. Either way it is piracy, taken as shots fired, and talked of; his people suspect her the more (their
  patrols the likelier to stop her, and enough of it makes her wanted), and any of their fighters near enough to see
  it come for her. (`SpaceHail.cpp`)
- **Haulers set on by raiders** near her call for help on the open channel. If she takes their part and they come
  through it, they send her something for it (250 cr a ship saved) and their people think the better of her.
- **Hunted**: wanted by a power, she has its marshals sent after her now and then while she flies. They come up in
  formation, guns quiet, take station on her quarter and hail her: pay the fine (600 cr and more the more they
  suspect her) and her name is cleared with them, or refuse and fight; fired on, run from or not answered, they fight.
  They come again as long as she is wanted. (`SpaceHunters.cpp`)
- **Her crew have a conscience** each, from upright to a hard case, shown on the crew page, and take what she does by
  it: piracy sours the upright hands (the one most put out says so) and pleases the hard cases; paying raiders off
  shames the hard cases; bribing a patrol or firing on the law sits worst with the upright; answering a mayday cheers
  everyone, the upright most; facing raiders down cheers them all. Their morale is what keeps them working and aboard.
- **In a battle**, a beaten warship may be told to strike (X) or strike unbidden, and a fighter may give it up and run;
  each group of a fleet has a nerve that breaks and is rallied (FLEET_DESIGN.md).

## Other systems to fly to (greybox, SpaceGalaxyTravel.cpp)

Until each has art of its own, every other system is Helion's bodies under new names (its sun, home world, moon,
Cinder and giant), with Helion's own places hidden and stand-ins put up for the world's places there:

- **Ports** (`SpaceGreybox`): a 36 m pad with a few blocks of buildings and a beacon, and a dock master who keeps the
  place's services (its market is the world's, its work, yard and crew as anywhere). Trade stations and yards orbit
  the home world on the deck of a great block; gas works orbit the giant; mining colonies stand on the moon or
  Cinder; havens on Cinder; the rest on the home world, on dry, gentle and open ground (no wood growing through).
- **Fields**: drifts of rock and ice where the world's fields are, made of what each holds.
- **Gates**: one for each lane out, 62,000 km out from the home world. A ship at a gate jumps for a fifth of a full
  jump's fuel, comes out 6 km inside the far system's gate facing its home world, and on a route of several lanes
  is pointed at the next gate on.
- **The galaxy map** (the map's first tab): the ten systems, their lanes, who controls each and what it is going
  through; a system picked is a route, shown as lanes, and the next gate becomes the destination.
- **Kept games**: the star is kept with the port; read back, the game builds that system and puts the ship on the
  port's pad with the pilot in the seat (checked by `python3 Tools/ue.py loadaway`).
- Convoy escorts are posted and flown in any system; pirate clans raid ports on the ground on foot (the clan with
  ships in the system, or a haven in it).

## Sieges where the player is (SpaceSieges.cpp)

A siege is the world's (the besiegers' strength against the garrison, hour by hour; storming after eight hours),
but near the player it is also fought: the garrison comes up over the place as ships, the besiegers' fleets are put
up a little way out, and they fight like any ships at war. What is shot down there is lost to the world (a ship the
fewer in a fleet, or in the garrison), so a player who joins in can break a garrison in minutes that would have held
out for days, or save a place by bringing its besiegers down.

## The underground (SpaceUnderground.cpp)

What the people of each place think of those who rule them, and what comes of it in the dark, after the
pattern of Andor: oppression breeds the rebellion it is meant to stop.

- **Mood** (unrest, 0–100) follows what is done to a place: its tax, what its people go without (staples
  worst), hard times, rule by a power not its own (occupation; worse by pirates), a member world's
  tribute, its system's state (lockdown, famine, bust; a boom calms), sieges, and the arrests made there
  lately. It moves a little each day. Very angry places strike (works half stopped) and riot.
- **Security**: every power but the pirates watches its places, the harder the angrier they are and the
  more its informers tell it (informers are placed where anger runs high, and cost it), and pays for it.
  Arrests thin the cells, but each one raises the anger of the place: martyrs recruit.
- **Cells** grow where people are angry, faster with a movement's organisers and its arms, slower under a
  keen watch; they kill the informers they find (and the watch rises); they wreck works, bomb barracks,
  set back the ships on a yard's slips.
- **Movements**: cells strong enough and answering to nobody found one, with a generated name, cause and
  leader and a banner of its own (a realm of kind Rebels in a free faction slot); nearby cells against the
  same power join it. It lives on dues from its cells, spends on organisers, saboteurs and arms from the
  Kites, and **rises** where its cells outnumber the garrison, the people are with it and it has arms put
  by: the place falls to it and it is at war with its old master, its lords raising hosts like any
  realm's. It goes back underground if it loses all it holds, and comes to an end after a week with
  neither cells nor places; at peace and holding its own, it has won and is a state.
- **Secession**: a member world whose people are angry enough with the government (and the realm's own
  grievance against it) may leave it, and is at war with it from then on.
- **The player**: contacts reveal a place's underground; the player can join a movement that trusts them,
  fund its cells, found and lead a movement of their own and call its risings, and take its work on
  Helion's boards (arms runs, sabotage, prisoners bought out), each risking being caught where the watch
  is keen.

## Companies (SpaceCorporation.cpp)

The player's company is a power like the corporations (Halvard, Okonjo, Deepvein): a faction slot of its own, its
treasury its money. What it owns is **holdings**: a share of the works at a place, paid each day for that share of
what the place made of the good, at the price there, less its inputs, less the place's owners' cut. It builds
**projects** the way the yards build ships: labour hours and tonnes of materials, worked only as the materials are
there (bought from the place and its neighbours), so the world's haulers are drawn to carry them. An **outpost** is a
new settlement of the company's own by a field of another system, its works the company's holdings.

## Lords as people (SpaceLords.cpp)

Each lord's opinion of the player (-100 to 100) is the currency of personal politics, as in Mount & Blade: earned with
work, ransoms, gifts and favours, lost with their realm's ships brought down. Lords want things of the player (money,
goods for a hungry fief), give what they know of their realm's security to those they trust, give land to their own
realm's well-thought-of lords, and can be won over, with their fiefs, by a player who leads a movement.

## Houses (SpaceHouses.cpp)

Mount & Blade's lords live in their halls between campaigns; here, between wars, rulers hold feasts at their seats.
A feast gathers the realm's free lords and a few friends from realms that get on with it, makes the realm's lords more
loyal, and is where marriages are made: between houses of two realms if a friend is there, which warms the two realms
to each other and holds them back from war (and makes a lord married abroad likelier to defect there). The player
attends by being in port at the feast, courts the unmarried there, and may marry into a house: a dowry, a spouse who
stays well disposed and runs the player's lands a little better, and the spouse's realm the warmer.
