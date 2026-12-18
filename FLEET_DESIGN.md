# Fleet combat: design

The owner's direction (2026-11-23): once ship combat is good, fleet combat is one of the game's core mechanics. Two
fleets fight, in space or in an atmosphere with ground and air combined; carriers launch fighters, different warships
have different jobs, capital ships are boarded and taken. Battles happen anywhere: fleets meeting in open space, or an
attack on a base. Fleets are divided into squadrons. Everyone aboard (the player and every NPC) has a post in a chain
of command (pilot, squadron leader, crew, security, ship captain, fleet captain) with its own responsibilities, in a
fight and out of one. Captains and leaders give orders through UI built for it, from a map of the battle. A ship's
captain need not fly her: they manage her fighter wing, targets and manoeuvres. A fleet captain handles the fleet as a
Mount & Blade commander handles an army: deep, tactical, formations and manoeuvres.

## What was learnt from games and doctrine that have done parts of this

| Source | What it does | What we take |
| --- | --- | --- |
| Mount & Blade II (battle orders) | Troops in formations, each given orders by key (move, hold, charge, follow me, fall back, formation shape, target a formation); the senior lord commands, others are given formations to lead ("sergeants"), and anything can be delegated to the AI. | Groups, each with a leader; orders by number key + order key; the highest-ranked commands and hands groups to subordinates (the player among them); delegate to AI. |
| Homeworld (strike groups, tactics) | Formations tied to stances: aggressive (claw: focus fire), neutral, evasive (loose, opportunity fire). Formations matter most on the approach and break up in a melee. | Each group has a formation and a stance; stance drives cohesion and how freely members pick their own targets. |
| Nebulous: Fleet Command | Sensors and signatures decide what you can see and shoot; ships close together show a bigger signature; running cool hides; damage is to components, with damage control. | Contacts on the battle map only as far as they are seen (we already have a signature: lights, drive, guns); groups bunched up are seen further; component damage on warships. |
| Carrier strike group doctrine | Layered defence: fighters on patrol far out, escorts ringed round the carrier for air defence; the air wing is the striking arm. | A carrier's squadrons can be put on patrol (CAP) over the fleet, sent to strike, or kept to escort; escorts screen the carrier in a ring. |
| EVE Online fleets | Fleet, wing, squad commanders; orders and broadcasts go down the levels; leaders' skills boost those under them. | Fleet captain, ship captains and squadron leaders; an order goes down the chain (with a delay that the leader's skill shortens); a good leader makes those under them better. |
| Battlefleet Gothic | Special orders (lock on, brace for impact, all ahead full, come about) taken on a leadership check; boarding actions decided by crews and modifiers. | Captains' special orders, with a chance of being carried out well that rises with the captain's skill; boarding by security parties against defenders. |
| Starsector | Carriers replace lost fighters over time; command points limit how many orders a commander can give. | Carriers replenish squadrons from their reserve; orders are not free: each needs the commander's attention (a short delay per order). |

## Every fight is one kind of event (the owner's direction, 2026-11-23)

Unlike Mount & Blade, ships jump: a fleet need not be together, nor arrive together, and it is not one fixed body on
the world's map. So there is no special "fleet battle": any fight, two fighters or two great fleets, is an
**engagement**, the same kind of event at every size. An engagement starts where ships of two sides that are at odds
come within reach of each other where the player is; it grows as others arrive (by jump, at any time, wherever they
were in the system: a lord's host called to help, a patrol that hears of it, raiders after the pickings) and shrinks
as they leave (destroyed, drawn off, jumped away). A side is not beaten while help is on its way. Its chain of command
forms from whoever is there: the senior of each side present commands it, the player too if they are the senior (or it
is their host), and each arriving group comes under it. NPCs and the player may still choose to keep their fleets
together, for the protection that gives; nothing makes them.

What there is now: battles from the world's fleets (two sides at war meeting near the player, or the player's host
laying siege) set out as engagements; once one is on, fleets of either side in the system are called and arrive by
jump over the next minute or two, and any of either side's that comes within 60 km jumps in; losses go back to the
world as they happen. Small fights are engagements too (`SpaceSkirmish.cpp`, checked by `python3 Tools/ue.py
skirmish`): once a ship out for the player, or for one of hers (her fighters, a convoy she escorts, a ship of her
side), is in it within 30 km (raiders on her, a bounty's wing, an ambush, a patrol at war with her realm), the fight
is set out from the craft already flying, taken in as they are: nothing is put up afresh, a bounty's raiders stay
wanted for it, a world fleet's craft still cost the world a ship each. Each side's craft are grouped by what they are
(a world fleet, the wing wanted for a bounty, a faction's raiders, haulers); the player commands her side (her ship
and her fighters, and any ship of her side there, which fights as its leader sees fit until she orders it); the
enemy's go on with what they were about until their leader thinks again. Word gets out (a small fight draws fewer,
less surely), and anything that comes near later joins the side it is on: more raiders, a patrol put up as it
passes, a fighter off her deck. The player leaving the field (jumping, cruising off) ends it for her as it stood. At
the end what was taken in is let go, the beaten running; renown goes by what the enemy brought (two raiders are a
day's work, a lord's host is talked of). The player's own fighters (off her deck, or
flown on her wing) are a squadron of their own in it, "Your wing", under her command: on her ship until she orders
otherwise (strike a group, patrol, escort another, recall), her locked target always theirs first. Still to do: fights
the player is not party to (two factions at it near her) are still the craft's own affair.

## The fleet

- **Fleet**: everything one side brings: its capital ships and their squadrons, under one **fleet captain**.
- **Groups**: what the fleet captain gives orders to. A **task group** is one or more capital ships (a carrier and its
  escorts; a line of corvettes) under the senior captain among them. A **squadron** is four to six fighters or
  bombers from a carrier (or flying from a base), under a **squadron leader**.
- **Ships**: each capital ship has a **captain** and a crew with posts: helm, gunners (one to each turret), engineers
  (damage control), security (repels boarders, and boards others), a flight deck crew on a carrier. Each fighter has
  its pilot.
- **Classes** (greybox stand-ins on the four models there are, until warships have art of their own):
  corvette (Halcyon), frigate (a heavier Halcyon), destroyer and cruiser (heavier Bastion hulls without a deck), carrier
  (Bastion), fighter and bomber (Shrike). Each has hull, shields, speed, turning, turrets (point defence that tracks
  fighters, main guns that hurt capital ships), and components that can be knocked out: engines, shields, guns,
  hangar, bridge.

## The chain of command

Every post is held by someone: a person with a name, a rank and a skill (0 green to 3 veteran). The player holds one
post; NPCs hold all the others and do their jobs as the player would.

| Post | Gives orders to | What they decide |
| --- | --- | --- |
| Fleet captain | task groups, squadrons | formation and stance of each group; where it goes (hold, advance, fall back, flank, follow the flagship, a point on the map); what it attacks (a group, a ship); a carrier's squadrons on patrol or striking; boarding; when to break off. |
| Ship captain | their ship, their crew, a carrier's squadrons | helm (keep station, close, keep at range, broadside, come about, all ahead full); targets for the turrets; launch, recall and task the squadrons; damage control first to which component; brace; send the boarding party. |
| Squadron leader | the pilots | attack a target, escort a ship, patrol over a point, break and attack freely, form up, return to the carrier. |
| Crew (gunner, engineer, security, pilot) | — | carry out what they are told: a gunner works the turret on the target given, an engineer mends what is first in the damage control order, security goes where it is sent. |

- Orders go **down** the chain and take time to arrive: a moment per level, shorter the better the leader. A
  subordinate does what they were last told, and does it as well as their skill allows; with no orders they do what
  their post would (a squadron with no target engages what threatens its carrier).
- **The AI holds every post the player does not.** The AI fleet captain reads the battle (who is stronger where,
  enemy carriers, damaged ships) and gives the same orders the player would; AI captains run their ships; AI leaders
  their squadrons.
- **The player at any post**: as a pilot they fly in their squadron and are told what to attack; as a squadron leader
  they also order their pilots; as a captain they can hand the helm to the helmsman and run the ship from the map;
  as fleet captain they command it all, and may still fly. Orders from above reach the player as orders on screen.
- **Delegating**: any group can be handed to the AI (its own leader then decides), as in Mount & Blade.

## Orders (the fleet captain's, by group)

- **Move**: hold here · advance on the enemy · fall back · follow the flagship · flank left · flank right · to a point.
- **Formation**: line abreast · column · wedge · wall · screen (a ring round a ship, for escorts).
- **Stance**: aggressive (close, focus fire on the target, formation loosens) · neutral · evasive (keep distance,
  fire at what comes near, keep formation loose and moving) · hold fire.
- **Target**: a group, or a ship; or the flagship's own target.
- **Strike craft**: launch · patrol over (the fleet or a ship) · strike (a target) · escort (a ship) · recall.
- **Board**: send a boarding party from a ship to a disabled enemy ship.
- **Delegate**: the group's own leader decides.
- **Rally** (F11): the fleet captain's own word to a broken or shaken group.

### Each group's nerve (built 2026-11-24, `SpaceFleet.cpp`, checked by `python3 Tools/ue.py fleet`)

Every group has a nerve, 0 to 100, set when it comes into the fight from its leader (a veteran's starts at 85, a
green one's at 55; task groups a little steadier than squadrons). It wears down with its own losses (more the smaller
the group, less the better led, worst when its leader's ship goes; a squadron, whose carrier makes its losses good,
feels each fighter less), with losses to its side's groups near it (a warship going is felt by all near, a fighter
hardly), with its
side's flagship lost (once, every group of the side), and with being badly outmatched where it is (three to one);
the other side's groups near a loss take heart from it, and a group with the odds two to one about it grows bolder.
Left alone twenty seconds it steadies back toward where it started (twice as fast near the fleet captain's ship).

- **Shaken** (under 40): it will not press in (an aggressive stance is fought as neutral), and orders take half as long
  again to reach it. The command view shows it ("shaken: ..." and the nerve in amber).
- **Broken** (under 20): out of the fight, falling back and evasive whatever it was told, its fighters home (or on
  patrol, with no deck); raiders' groups that break run for good. Its neighbours on its side take it hard. A broken
  group counts for little in the side's strength (which the AI fleet captain weighs in deciding to draw off). It
  rallies of itself after twenty seconds out of it, once its nerve is back over 35; or it is rallied: the AI fleet
  captain tries whenever it thinks (the better the captain, the surer), the player as fleet captain with F11 (the
  surer the higher she stands, and with her ship near it). Rallied, its nerve is back to at least 45 and its orders
  reach it at once; a group not rallied cannot be tried again for 45 seconds.
- The player's own group never breaks: her ship is hers to keep in the fight.

### Striking colours (built 2026-11-24, `SpaceFleet.cpp`, `SpaceWarship.cpp`)

A warship can be told to strike (the player hails her locked target with X from the pilot's seat, within 30 km; an AI
fleet captain tells every helpless enemy warship near its own, sooner that than a boarding). Whether her captain
strikes is by how beaten she is (engines gone, hull and shields low, guns silenced), her group's nerve (none, broken)
and the odds about her (theirs to hers within 20 km, helpless ships counting little), less with a better captain; told
and refused, her people are a little the steadier for having said no, and she cannot be asked again for twenty seconds.
A ship whose engines are gone, in a group with its nerve all but gone and the enemy near, may strike unbidden. Struck,
she is the other side's prize as if boarded and taken: her people prisoners, a prize crew of four aboard, she joins
their line, and the world counts her captured. A fighter told to give it up runs for good if its group's nerve is low
and it is hurt (or its group broken).

## Boarding

A capital ship whose engines or shields are out, or whose hull is low, can be boarded. A ship carrying security sends
a party (an assault boat flies them across; it can be shot down). Aboard, the party fights the defenders (her security,
and her crew at a fraction), over a minute or two, with modifiers for skill, for the defenders' ship being braced or
disabled, and for who leads. Won, the ship is taken: she changes sides and fights on (short-handed); lost, the party is
gone. Later, the player leads a boarding on foot through the ship's own decks.

### Boarding a warship (deepened 2026-11-24, `SpaceWarship.cpp`)

The party goes across in a boat, a while for each kilometre, and her point defence may shoot it down on the way
(a beaten ship's gunners mostly have other things on their minds). Aboard, it is fought compartment by compartment
along her own plans (her model's rooms and doors), from her way in toward her bridge: her people hold each doorway
from behind its edges, counter-attack while they have the numbers (and can push the boarders back a compartment),
and make a last stand at the door of the bridge. A doorway falls when its holders have lost a third of themselves at
it or are swamped; with each compartment goes what is in it (her engines with engineering, her guns with gunnery,
her deck with the hangar). The boarders break and make for their boat when too many are down against too many still
standing; the survivors go back to the ship that sent them. Her bridge taken, she is theirs, her people prisoners; a
proud captain at the last door may scuttle her instead, boarders and all. The command view shows each boarding as it
stands ("her people making a last stand at the bridge door"), and the battle's messages tell it as it goes.

The player's own ship is part of this both ways. Beaten and helpless (no shields, barely moving, or her hull low), an
enemy warship alongside with security to spare may put marines aboard her, fought on foot as below. And her own
security can be sent: with her group ordered to board (F6) and a disabled enemy within nine kilometres, those of her
security who are fit go across in the boat; the fight aboard the prize goes as any, and they come back (or not) by
how it went: those still on their feet, and with her taken half the wounded too; the rest are lost to the books. Her
people taken come back with them to the brig.

### The captain leading a boarding herself (`SpaceBoardingAction.cpp`)

With "lead the boarding party yourself" set (Y) and the captain on her feet aboard her ship when the party goes, she
goes across with them, and the boarding is fought on foot. The prize stands on a ship that can be walked (a corvette
or frigate on the Halcyon, the bigger ships on the Bastion), so a shell of her own model is put where she lies (the
prize herself out of sight and held still while it lasts) and the captain and her security come in by her way in.
The prize's people (her security, and her crew with arms, by her strength) start at the doorways back along the way to
her bridge; their mind holds the first doorway between the boarders and the bridge from its far side, hunts them
while they are the more, falls back to a last stand on the bridge, and when it is hopeless those close to the
boarders give up. The captain's people stay with her and fight what she fights. Her bridge held with none of hers on
their feet in it for six seconds, or all of hers down or given up, she is taken: on the captain's side in the battle
from then on, her people to the brig. The captain shot down, her people carry her back and the prize is still her
own. Either way the captain is put back aboard her ship where she left it, and her people (those who came through it)
go back to their posts, the better for it. Her own ship meanwhile is flown by her helmsman.

### A fight aboard the player's own ship (built 2026-11-24, `SpaceAboard.cpp`, checked by `python3 Tools/ue.py boarders`)

(The owner's direction, 2026-11-24: think of every aspect; NPCs need deep systems for handling boarders and for
taking instructions.) Aboard a ship that can be walked in, a boarding is fought by people, compartment by
compartment. Her plans name her compartments (bridge, avionics, quarters, midships, engineering, gunnery, the hold)
and the doorways and stairs between them, and the way in from outside (her ramp, a gangway). Two minds give everyone
aboard a duty twice a second, and each person carries theirs out with reflexes of their own:

- **The ship's company.** Boarders aboard (or cutting their way in) sound action stations. By the captain's standing
  order, or with none the senior hand's own judgement: the armed hold the first doorway between the boarders and the
  bridge, from behind its edges (two to a doorway, then a second rank; held, they are harder to hit), or go after
  the boarders once there are enough of them to; her gunners stay on the turrets while there is a fight outside as
  well; an engineer keeps the machinery going while the fight is two doors away or more, and otherwise, like anyone
  unarmed, keeps out of it in the compartment furthest from it. They call out where the boarders are, who is down,
  who has given up.
- **Orders (Y)**, given to all hands from the helm or on foot: your own judgement; repel boarders (hunt them); hold the
  bridge; hold engineering; guard the hold; on me (the armed come with the captain). The senior hands answer, and they
  act on it a beat later. A dangerous order (out after them, or along with the captain) is not carried out by
  everyone low in spirits: some say so and hold the bridge instead (the lower, the likelier; a veteran less so). Near
  the captain on her feet, they shoot straighter. Their tempers tell too: a sharp one shoots straighter, a steady one
  is less put off a dangerous order by low spirits and a greedy one more; among boarders, a proud one is slow to give
  up and a greedy one quick. The same page says who is doing what, how hurt each is, and their
  grade.
- **Wounds.** Shot down aboard is mostly not killed: down and bleeding for most of a minute. A mate goes to them when
  it is safe to (whoever has a medical kit first) and patches them up from their own kit or the ship's stores; with a
  stim they are up but weak; with nothing, the bleeding is stopped and they stay down. Anyone hurt with a kit or a
  stim on them patches themself up behind cover. The captain can do it too (F), from their own pack.
- **The boarding party** has a leader (the next best takes over if he falls) and something it came for: her hold
  (stripped a tonne at a time and carried off), her machinery (wrecked bay by bay), or her bridge (held, the pilot
  dragged from the seat, and then her purse and what they can carry). They stack up at each doorway and go through
  together, push on while they outnumber what is in their way and otherwise stop and trade shots. They break when
  half are down (or their leader, with as many against them as they are): some give up there and then, more readily
  when hurt and cornered; the rest make for the way in and are gone. What they took comes back if none got away.
- **Prisoners.** Those who give up kneel with their hands up and are taken to the brig by the crew (or the captain,
  F); a boarder who is down can be patched up and taken. Prisoners are kept with the game and dealt with at a port's
  jobs board: handed over for a bounty where they are wanted (raiders anywhere, enemies of the port's owner), bought
  back by their own people (a ransom, not liked), or let go (liked by their own).
- **Getting about.** Everyone aboard goes by her own ways (her plans' walk graph); a fresh way is made only when the
  goal has moved, never halfway up a stair, and someone blocked by a body that will not give way settles where they
  are if it is near enough (or, sheltering, anywhere in the right compartment).
- **After it.** The wounded mend slowly once the alarm is off; those who stood it gain experience (more for a fight
  won, more again for a boarding party that took its prize), and at ten and twenty-five points rise to seasoned and
  veteran, which tells in their shooting, their nerve and how quick they are with a kit.

### Life aboard, and damage

- **Watches.** With four or more aboard her crew keep two watches by turns (the ship's day in two); fewer keep the one
  and take their meals in turn. Off watch they get something from the galley, eat at the mess (on its stools), sleep
  in their berths (lying down in them), and are up again a little before their watch. An engineer is up for anything
  badly wanting mending, watch or no watch. A fight outside, an alarm, a fire or a breach turns everyone out. Off
  watch nobody carries their weapon. (Her plans give her berths; the mess and the galley are noted from her model.)
- **Prize money.** A fight won (more for a greater one) or a prize taken (by her party, or by her own hand on foot) is
  owed to her crew as their share. Shared out from the Y page, their spirits rise; left owing past a day, they sour a
  little each day and grumble about it at the mess. It is kept with the game.
- **Talk at the mess.** Two sat at the mess talk now and then (heard if the captain is near): of the last boarding,
  the prisoners in the brig, the machinery playing up, how they feel about the ship and their pay (by their spirits),
  where she is bound.
- **Fires and breaches.** A hit that gets through her shields may set the compartment it strikes burning (the harder
  the hit, the likelier), and a heavy one on a hull already weakened may hole it. A fire grows, spreads through the
  doorways once it is well alight, cooks the machinery in it, scorches the hull when it rages, and hurts whoever is in
  it; two hands go to each and put it out (the better hands faster). A breach vents the compartment (cold and airless
  for whoever is in it, the hull weakening round the hole) until one of them, an engineer first, patches it: quickly
  with a hull patch from the stores, slowly without. Open to space, a fire starves. While boarders are aboard only
  the unarmed are spared for it, and not where the boarders are. Flames show about the compartment; the Y page lists
  the damage and who is at it.

### The captain's other words to her crew (Y)

Sound action stations (everyone out of their berths to their battle posts, security standing to at the way in, the
lamps red) and stand down again; brace for impact (twelve seconds of hits doing less, her turrets slower; not again
for a while); lock on (twenty seconds of straighter shooting from her gunners).

The same page orders her gunners (fire at will; the captain's target only; point defence, only what comes within
nine hundred metres; hold fire), her engineers' first care (whatever matters most, or engines, shields, the power
plant, the turrets, life support first), and whoever takes the helm when she leaves the seat in flight: her pilot,
else her navigator, walks to the controls and flies her (hold her steady, evade, close with the target, break off)
until she sits down again. Gunners work their turrets whether the captain is at the helm or not.

### The captain at a turret

At one of her turrets' gunner's posts the captain can take the turret herself (F): her view is from the turret, the
mouse lays its guns, the left button fires them where they point (her locked target's lead marked in the sight), and
whoever has the helm flies her by her orders meanwhile; F again leaves it. Shot down at it, she is out of it first.

### Captains' special orders (warships, `SpaceWarship.cpp`)

Brace for impact (hits do less for twelve seconds, her guns slower), all ahead full (faster for twenty, slower to
turn), come about (round in half the time for ten, slower), lock on (straighter shooting for twenty). Each is a
leadership check (a green captain's order is carried out a little more often than not, a veteran's always, a
wrecked bridge makes it harder); botched, nothing comes of it for ten seconds; carried out, the next waits a while.
AI captains give them by their own judgement (brace when it is going hard, come about when the target is round
behind, lock on with a capital ship in reach, all ahead full when far from their place); the fleet captain gives
them to a group from the command view (F9). The command view shows each in hand on the ship's label.

## The command view

(Changed 2026-11-23 at the owner's suggestion: rather than a drawn map, the battle itself from above.) U opens a camera
over the battle, moved about it (W A S D along the battle's plane, Q E round it, the mouse wheel or R F in and out, Z X
tilt, Space back to the selected group). Over the 3D view: the battle's plane as a faint grid, every ship of the
player's side bracketed in its colour, every enemy ship the fleet sees in red, each with a stalk down to the plane so
its height reads; each group named (with its number key); the selected group's target line, the point it makes for,
and its ships' places in the formation. Enemy ships the fleet does not see are not shown at all (they are hidden from
the camera too): what is seen is what is within 35 km of one of the side's warships, or 15 km of a fighter or of the
player's ship. A click on one of the player's ships picks its group (or 1-9); a right click on an enemy ship sends the
group at its group, on open space sends it there (on the plane through it); the order keys as below; P slows time
while the commander thinks. Beside it, the order of battle (every group, its leader and their skill, its ships, its
orders and what it is doing, orders still on their way), the enemy as seen, and what has happened. While it is open,
the player's helm holds her as she is.

Order keys: Move F1, Formation F2, Stance F3, Target F4, Strike craft F5, Board F6, hand to their leader F7, sound
the retreat F8, captains' special orders F9, troops down on a place under siege F10.

## Where battles happen

- In space: two fleets meeting on a lane or at a place; an attack on a station or a base (its own guns and fighters on
  the defending side); a siege (the besiegers against the garrison and whatever relieves it).
- In an atmosphere (later): ships and fighters over a ground battle, with ground forces on the surface, air support
  called in, dropships landing troops.
- The world's fleets (`FSpaceWorld`) become a battle's fleets where the player is: a host's strength becomes ships of
  classes, its lord the fleet captain; what is lost in the battle is lost to the world.

## The order it is built in

1. **The fleet battle itself** (built 2026-11-23, first version; `SpaceWarship.*`, `SpaceFleet.*`,
   `SpaceFleetGame.cpp`, checked by `python3 Tools/ue.py fleet`): warships flown by the AI (turrets for point defence
   and main guns, components knocked out and mended, a helm that keeps formation and turns broadside, carriers' decks),
   fleets of task groups and squadrons, the chain of command with every post held (named officers with skills that
   set how fast orders get through), formations, stances, move orders, targets, strike-craft orders, boarding (with
   odds the AI weighs), the AI fleet captain and group leaders, the battle's end (destroyed, drawn off, or the
   player's ship lost), and the command view. Not yet: the player as ship captain or squadron leader in play (the
   posts exist), ship captains' special orders, damage-control priorities from the UI, sensors beyond range (jamming,
   signatures of groups), bombers as their own class.
2. **Into the world** (built 2026-11-24, first version; `SpaceFleetWorld.cpp`, checked by `python3 Tools/ue.py
   fleetworld` and `siege`): hosts and fleets of two sides at war meeting where the player is, and the player's host
   laying siege (the garrison as warships and a station flight), become engagements; world fleets are set out as
   warships of classes that fit them, each craft a share of its fleet's ships; the world leaves them be while it is
   fought; losses go back as they happen (ships, or the garrison), prizes to the player's host or realm; the beaten
   make for home; the player commands their own host's side, or serves at a post by rank and ship (ship captain,
   pilot) with orders and an ordered target on the HUD. Engagements are open: either side's fleets in the system are
   called and come by jump, any that comes within 60 km jumps in, a side is not beaten while help is coming. The
   player's own group forms on them only when told to; other lords' fleets fight as they see fit until ordered; any
   group given a new way of moving re-forms from where its ships are; a garrison whose place falls stands down.
3. **Every fight through the engagement** (built 2026-11-24, first version; `SpaceSkirmish.cpp`, checked by
   `python3 Tools/ue.py skirmish`): raiders on the player, a bounty's wing, convoys' ambushes and patrols at odds with
   her become engagements from the craft already flying, so any fight can grow as others jump in or come near. Then
   **the player's crew under the same chain**: her wing given orders through the engagement; the crew of the player's
   own ship as posts given orders; the player as a gunner or security on someone else's ship.
4. **Atmosphere**: combined battles over the ground (first version 2026-11-24, `SpaceGroundAssault.cpp`): a siege
   engagement over a place on a world's surface, with the player near it, is fought on the ground as well. Once the
   besiegers have the better of it overhead (or near enough), half a minute in (or, the player commanding them, when
   she orders it: F10 in the command view), a dropship comes down beyond the place's way in with their troops aboard
   (more for a stronger side); landed, they come out and on, and it sits a while and lifts away. Shot down on the
   way, the troops are lost with it and the assault has failed; more of the garrison turns out on
   foot every forty seconds while it has the strength (twice more at most); they come on on foot and the place's watch
   turns out against them. Each side's fighters over the place strafe the other side's people on the ground. Troops
   still standing when the watch is beaten (or after four minutes) break the place's garrison, and it falls to the
   besiegers when the world next looks at its sieges; troops all down, the assault has failed. The player can land
   and fight with either, or give air support with her guns. A second wave, once: if the first is faring badly a
   while on the ground (down to half the watch's number or fewer, or held up a minute and a half), or was beaten off
   or shot down, and the besiegers still have the air (surely so, the first beaten), a second dropship brings two to
   five more, who join the fight if it is still on or start it again; the player commanding them sends it with F10
   again. Still to do: vehicles.
5. **Warships with art of their own**.
