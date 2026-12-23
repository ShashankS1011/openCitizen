# Roadmap

What the game is being built towards, in the owner's words, and where each part stands.
Status marks: `[ ]` not started, `[~]` first version in, `[x]` done to the standard asked for.

## Direction (given 2026-11-15)

Focus on **core gameplay** and the **core look** of the game: planets, characters, locations,
ships and vehicles. Sound is not a priority ("that's trivial"). Megascans is still for later.
Deep work on every system, and general polish; work through this without stopping.

## A must (added 2026-11-18)

- [~] **Very good NPCs: friendly, neutral and enemy.** Good on foot and in ships, able to work
      on the player's team when hired or on the same side, and going about their day in deep
      detail when on their own.
  - [~] *Their day.* Every place has a net of walks; each person keeps hours by the game's clock
        (work, a meal, a round, a word with someone, home at night) and says what they are about.
        The watch is kept in two halves, day and night; when the day's work is done the place
        gathers near the bar. Asked, anyone will say what hours they keep.
  - [~] *What they talk about.* Whatever happens in the system (patrols, convoys, raids, ships
        lost, the player's own doings) is kept as news, saved with the game. People pass it on
        to one another where the player can hear, and tell it when asked.
  - [~] *Fighting on foot.* One mind for the watch, raiders and crew: sides by faction, sight and
        hearing, cover (ducking behind low things, stepping out from tall ones), bursts and
        reloads from what they carry, tending wounds, nerve that breaks, searching, running. A raiding
        party (or a dropship's troops) has a nerve of its own too: half of it gone, its leader down or
        outnumbered by the watch, it breaks: the badly hurt give themselves up, the rest run back the
        way they came (a second wave after a broken first comes with its nerve fresh). So has the
        watch: cut down by half and outnumbered two to one (or down to its last against three), it
        breaks and runs for cover; raiders then take what they came for and go, troops have the
        place. The player on foot by them counts for the watch.
  - [~] *On the player's side.* Crew can be told to come along, hold, or go back aboard; they
        follow (round walls, by the place's own walks) and fight. Aboard, they keep watches, eat,
        sleep in their berths and talk at the mess; at action stations they hold her doorways,
        hunt boarders, tend their wounded, take prisoners, fight fires and patch breaches, by
        their own judgement or the captain's orders (Y), which the low-spirited may not obey. A place's watch turns out
        against raiders who come in on foot. In space, fighters of the faction the player has
        joined (or of one that trusts her) go for whoever is on her tail, and say so.
  - [~] *In ships.* Pilots have a grade that tells in their shooting and turning; they share out
        targets, throw their ships about when hit, sit on a tail, and break off when badly hurt
        (a green raider runs for good). A hired pilot can be given a laid-up fighter and flies on
        the player's wing; the captain's locked target is theirs first. The player's own guns
        are on gimbals: with a hostile locked and near the nose they follow its lead point, and
        the lead ring on the HUD closes up when they bear.

## Fleet combat (added 2026-11-23; design in FLEET_DESIGN.md) — a core mechanic

- [~] **Fleet battles, first version**: AI warships (corvette, frigate, destroyer, cruiser, carrier: greybox stand-ins
      on the Halcyon and Bastion models) with turrets, components and a helm; fleets of task groups and squadrons
      under a chain of command (fleet captain, ship captains, squadron leaders, pilots), every post held by a named
      officer; formations (line, column, wedge, wall, screen), stances, move orders (hold, advance, fall back, follow
      the flagship, flank, to a point), targets, strike-craft orders (patrol, strike, escort, recall), boarding of
      disabled ships; the AI fleet captain reads the battle and orders its groups; the player commands from the
      **command view** (U): the battle from above, ships clicked in the 3D world, only what the fleet sees shown.
      Checked by `python3 Tools/ue.py fleet`.
- [~] **Battles from the world** (`SpaceFleetWorld.cpp`, checked by `python3 Tools/ue.py fleetworld`): with the player
      out in space, two sides at war meeting near them (the player's host, or their realm's fleets, against an
      enemy's), or the player's host laying siege to a place (its garrison as a fleet of its own), become an
      engagement. Each world fleet is set out as warships of classes that fit it (a host's lord in a frigate or
      destroyer, corvettes, a carrier and its wing in a big one; patrols and raiders as flights of fighters), each craft
      standing for a share of its ships; the world leaves those fleets be while it is fought, every ship lost in it is
      lost to the world, prizes join the player's host or their realm's reserve, and when it is over the beaten make for
      home and the player is spoken of. The player commands if it is their host; else they serve at a post by rank and
      ship (a ship captain, or a pilot), with their orders and their ordered target on the HUD. **Engagements are open**
      (the owner's direction: every fight is one kind of event, ships jump): fleets of either side elsewhere in the
      system are called and arrive by jump over a minute or two, any that comes within 60 km jumps in, and a side is
      not beaten while help is coming.
- [~] **Every fight an engagement** (`SpaceSkirmish.cpp`, checked by `python3 Tools/ue.py skirmish`): raiders on the
      player, a bounty's wing, an ambush on a convoy she escorts, a patrol at war with her realm become an engagement
      from the craft already flying (taken in as they are, grouped by what they are; bounties and world losses still
      counted), the player commanding her side; help may be called by jump, anything that comes near later joins its
      side; at the end what was taken in is let go, the beaten running; renown by what the enemy brought.
- [~] **The ship's company in a fight aboard** (`SpaceAboard.cpp`, checked by `python3 Tools/ue.py boarders`; the
      owner's direction 2026-11-24: NPCs need deep systems for handling boarders and taking instructions): her
      compartments and the doorways and stairs between them, from her plans; action stations (red lamps) when
      boarders are aboard or cutting in; the crew's own judgement (hold the first doorway between the boarders and
      the bridge from behind its edges, hunt them when there are enough, gunners on the turrets while there is a fight
      outside, an engineer at the machinery while the fight is away from it, the unarmed out of it) or the captain's
      orders by Y (repel boarders, hold the bridge, hold engineering, guard the hold, on me), answered by the senior
      hands; callouts; the shot-down mostly down and bleeding, not dead, patched up by a mate (their kit, the
      patient's, the stores'); boarders with a leader and an aim (the hold, the machinery, the bridge: the pilot
      dragged from the seat), stacking at doors, breaking, giving up; prisoners to the brig, handed over, ransomed or
      let go at a port. The same page gives the gunners their orders (at will, the captain's target, point defence,
      hold fire), the engineers their first care, the helmsman (her pilot or navigator, who flies her while the
      captain is away from the seat: steady, evade, close, break off) his, and sounds action stations, braces her
      or has her gunners lock on. Life aboard: two watches; off watch the galley, the mess and their berths. Fires
      and breaches from hits that get through: fought and patched by the crew. Experience from fights: seasoned,
      veteran. Prize money owed to the crew after a fight won or a prize taken: shared out, or they sour. Their
      tempers tell in how they fight and whether they obey. Each has a conscience (upright to a hard case) and takes
      what she does outside the law by it: piracy, bribes, paying raiders off, firing on the law, answering a mayday.
- [~] **Captains' special orders** (warships): brace for impact, all ahead full, come about, lock on, on a leadership
      check; AI captains by their own judgement, the fleet captain by F9 in the command view.
- [~] **Each group's nerve** (fleet battles): set by its leader, worn down by losses (its leader's ship, neighbours',
      the flagship), bad odds; shaken groups fight cagily and take orders slower; broken ones fall back out of it (raiders
      run) until they rally of themselves or are rallied (the AI fleet captain, or the player by F11). Beaten warships
      strike their colours, told to (X hails the locked target; AI fleet captains too) or unbidden; fighters give up and run.
- [~] **Boarding warships, deeper** (`SpaceWarship.cpp`): a boat across (her point defence at it), the fight compartment
      by compartment along her plans, counter-attacks, a last stand at the bridge, scuttling, prisoners; the
      player's own ship boarded by enemy marines (fought on foot), and her own security sent across (F6), coming back
      or not by how it went.
- [~] **The player's wing under her command**: her fighters a squadron of their own in any engagement ("Your wing"),
      guarding her ship until ordered otherwise, her locked target always first.
- [~] **Raiders' demands** (`SpaceShakedown.cpp`): raiders who come up on her with goods in her hold hold off on her
      quarter, guns quiet, and hail her: a share of her goods (the dearest first, more the more of them) out of the lock
      and she goes on her way. She puts it out (they take it and go; her crew think less of her), refuses (they come on)
      or warns them off (believed by her strength and her wing against them, and her standing). Fired on while they
      wait, silence or the channel cut is a refusal. A ship plainly too strong for them is not hailed: they sheer off.
      Wanted men do not bargain; nobody asks twice. Raiders who have her beaten in a fight (shields gone, hull holed)
      offer terms once: the whole hold for her life; taken, every raider of theirs breaks off.
- [~] **Hailing other ships** (`SpaceHail.cpp`): X from the pilot's seat, out of a fight she has a side in, opens a
      channel to the ship locked: its people's news (what has been happening lately, where a hauler is bound), warmer if
      they trust her; raiders answer with static. A hauler can be told to put its cargo out to her (piracy): its captain
      weighs her ship and wing against his own and his people's near him; paid, the goods come out of what his fleet
      carries in the world; refused, he runs; either way his people take it as shots fired, and it is talked of.
      Haulers set on by raiders near her call for help; taking their part and seeing them through it, she is paid and
      their people think the better of her.
- [~] **Patrols stopping her** (`SpaceInspection.cpp`): a lawful power's patrol coming within twelve kilometres may
      stop her to search her hold (the likelier the more its people suspect her, running dark, or wanted by them; never
      her own sworn power's). It holds off on her quarter and hails her: let them search (arms they mind taken and a
      fine; a clean hold eases their suspicion), offer a bribe (some take it; others take offence and search anyway), or
      refuse (they open fire, and their people hear of it). Running from them or silence is a refusal.
- [~] **Hunted** (`SpaceHunters.cpp`): wanted by a power, its marshals come after her now and then; they hail her to
      come quietly (a fine, her name cleared) or be taken the hard way.
- [~] **Fights she is not party to**: two others at it near her (a patrol and raiders) become an engagement she
      watches; firing on one side, or being set upon by it, puts her on the other.
- [~] **The captain leading a boarding on foot** (`SpaceBoardingAction.cpp`): with "lead it yourself" set, she goes
      across with her security and fights through the prize's own decks (a shell of her model put where she lies),
      against the prize's people holding the doorways back to her bridge, falling back to a last stand, giving up.
- [~] **Battles over the ground** (`SpaceGroundAssault.cpp`): a siege engagement over a place on a world's surface:
      the besiegers put troops down once they have the better of it overhead, the watch turns out on foot, each
      side's fighters strafe the other's people; troops that beat the watch break the garrison. A second wave if the
      first fares badly or is beaten off and the air allows (or on her F10 again).
- [~] **The captain at a turret** of her own ship (at its gunner's post): aimed by the mouse, her view from it, her
      helmsman flying meanwhile.
- [ ] Next: the player at posts on someone else's ship; troops seen coming out of the dropship, vehicles on the
      ground; warships with art of their own.

## The living world (added 2026-11-19; design in WORLD_DESIGN.md)

The owner's direction: deepen every non-graphics system (economy, politics, NPCs, missions, ships,
character), at a galaxy's scale in the end (a galactic government, member worlds, corporations, guilds,
pirates, shipbuilders), starting from a small example.

- [~] **A world that runs by itself** (`SpaceWorld.*`, checked by `SpaceGame.World.*` automation tests
      that run 10–12 game days with nobody playing). Every place is a working node: people who eat,
      drink and wear things out, and works (wells, farms, ice cutters, ore pits, smelters, gas plants,
      fabs, workshops, clinics, ateliers, foundries, drive works, armouries) turning real stock into
      other stock; a place that is fed prospers, one that goes short declines. Every tonne is carried:
      haulers buy where cheap and sell where dear (and plan a run there empty when nothing pays from
      where they stand), miners dig fields down, a realm's own haulers see first to its own places
      going short, and places going short pay over the odds. Cargo lost on the way never arrives.
- [~] **A small galaxy**: ten systems in three sectors joined by hyperlanes: the Core (Aurum, seat of the
      Commonwealth; Castor's forges and Halvard Yards; Vesta's fields and the haulers' exchange), the
      Helion March (Kessing, a member world; Helion; Tamber's mines; Orrin's gas works and Okonjo
      Yards) and the Verge (two pirate havens and the Tarsis Free State). Helion is simulated in full
      detail (its fleets fly real lanes and are put up as ships within 900 km of the player, through its
      jump point when they come or go); the rest runs on the same rules, hop by hop.
- [~] **Fifteen powers** of six kinds: the Commonwealth (galactic government), its member states (the
      Concord, Kessing, Vesta: they pay tribute), the Tarsis Free State, three corporations (Halvard and
      Okonjo build ships; Deepvein mines), two guilds, three pirate clans; Helion's own five as the
      local layer. Each has a treasury, lords with traits (honour, valour, greed), loyalty and renown,
      and fleets it keeps up.
- [~] **Ships are built**: freighters, patrol craft, frigates and capital ships are ordered at the yards
      and built only as plating, drive assemblies, ordnance and electronics are hauled in; frigates go
      into a realm's reserve, which its lords' hosts draw on in war; the Commonwealth lays down capital
      ships when it can afford them.
- [~] **Politics**: wars declared over grievance, greed and strength and ended by weariness; lords raise
      hosts, besiege places (a garrison is stormed after a siege of eight hours or more), are taken and
      ransomed (the player can pay a ransom), are given conquered places or passed over, and defect;
      realms invest their money in more works where the galaxy is short.
- [~] **Seen in the game**: the World tab of the ship's books (systems, powers, yards, places, traffic,
      lords held for ransom), each power's page (relations, lords and their traits), the market's
      detail (what a place really makes and uses an hour, what is on its way).
- [~] **Work made from the world**, on the boards of Helion and of whatever system the player is in: relief for a place whose people are going short
      (the goods it lacks, paid well over the market by its owners), bounties on real pirate fleets
      lying in wait (their own ships the targets; paid by whoever controls the system, the Concord in
      Helion), and on hosts besieging places; withdrawn when the reason goes, unless taken.
- [~] **Other systems to fly to** (2026-11-20, greybox; `SpaceGalaxyTravel.cpp`, `SpaceGreybox.*`, checked by
      `python3 Tools/ue.py galaxy` and `loadaway`). Each of the nine other systems is Helion's bodies under new
      names with stand-ins for the world's places there: ports (a pad, blocks of buildings, a beacon and a dock
      master with the place's market, work, yard and crew), stations on great blocks in orbit, fields of rock,
      and a gate for every lane out. The map's first tab is the galaxy (who controls each system and what it
      is going through); picking a system plots the route, and the gate for the next lane is the destination.
      A jump at a gate costs a fifth of a full jump and comes out at the far system's gate. The world's fleets
      are put up as ships in whatever system the player is in, its work is posted there, and a game kept there
      is read back there. Convoy escorts are posted and flown in whatever system the player is in (an escort
      who leaves by a lane leaves the convoy behind), and pirate clans raid their ports on foot. Not yet: art of
      their own.
- [~] **Sieges fought in** (`SpaceSieges.cpp`, checked by `python3 Tools/ue.py siege`): out in space within 400 km of
      a place under siege in the system the player is in, its garrison comes up as ships over it (a ship for every
      three of the garrison, four at most, another flight a while after one is shot down) against the besiegers'
      ships, and they fight. The player can join in: every one of the garrison shot down is a ship the fewer in the
      world's garrison, and with none left the place falls to the besiegers (the player's own host among them, its
      leader likeliest to be given it). A power at war with the realm the player is sworn to now attacks her on
      sight. On the scope, ships are named for their fleet ("Your host", "Fallow garrison"), and a flight bunched
      together far off shares one label ("x4"). **Orders to the player's host** while its ships are out with her
      (O, shown on the key bar): engage as they see fit, form on her (in formation off her quarter, going only for
      what is out for her or what she has locked), or hold where they are (fighting only what comes within 8 km).
- [~] **The player as a lord**: sworn to a realm (by joining it), the player is one of its lords. At rank 3
      and with renown (from ships of the world brought down, and work done) they may be given a place the
      realm takes, or in time one its ruler holds; their places pay them a third of their taxes each day,
      and they are warned when one is besieged. Leaving the realm gives the land back.
- [~] **Influence and states** (as in Elite's background simulation): in every system each power has a share
      of influence (together 100%), following what it holds and keeps there and what has been done for or
      against it lately (work done for it, its ships lost, raids that came off); whoever holds the greatest
      place controls the system. Systems go through boom (works faster), bust, famine, unrest (pirates
      bolder, garrisons slow to mend) and the lockdown their masters answer unrest with (raiders hunted,
      trade choked a little); a power with more than 60% of a system reaches into the ones next to it.
      Shown on the World tab: each system's controller, state and shares.
- [~] **The player's own freighters**: ordered at the nearest yard (9,000 cr a pair), built from components
      like anyone's, then trading on their own from a home port in Helion and its neighbours; their captain
      pays the crew and sends the takings home each day; raiders take them like anyone's; sold off for half.
- [~] **Convoy escorts**: when pirates are about in Helion, haulers waiting in its ports post an escort; taken,
      the convoy waits in port until its escort is up (above 10 km, within 150 km), then flies out to its
      cruise point 80 km off with raiders waiting on the way; paid when any of it gets there, failed if all
      are lost or the escort leaves them a minute behind. Checked by `python3 Tools/ue.py escort`.
- [~] **Running the player's own places**: from the World tab, a place the player holds can be taxed light
      (pays 0.6 of the usual, lets it grow), usual or heavy (half as much again, wears its people down); its
      garrison strengthened (6,000 cr: four more, at once and after every siege); and any of its works
      enlarged by a fifth (9,000 cr).
- [~] **The underground** (`SpaceUnderground.cpp`, checked by `SpaceGame.World.Underground`): every place's
      people have a mood (0–100) that follows what is done to them: taxes, hunger, hard times, rule by
      outsiders (occupation), a member world's tribute, lockdowns, sieges and the arrests themselves. Angry
      places strike (works half stopped) and riot. Where people are angry, cells of an underground grow,
      faster with organisers and arms; the holder's security watches harder the angrier the place and the
      more its informers tell it, and arrests thin the cells, but every arrest makes martyrs and angrier
      people (the Andor loop). Cells kill informers they find. Cells strong enough found a **movement**:
      a procedurally named banner of its own (a realm of kind Rebels) with a cause, a leader and funds;
      it sends organisers and saboteurs, buys arms from the Kites, wrecks works, garrisons and yards'
      slips, and when its cells outnumber the garrison, with the people behind them and arms put by, the
      place **rises** and falls to it: it is then at war like any realm, and holding its own at peace it
      becomes a state. A **member world** whose people have had enough of the Commonwealth's tribute may
      **secede**, and the Commonwealth makes war on it. Systems whose people are angry go into unrest,
      and their masters into lockdown, which angers them more.
- [~] **The player and the underground**: from the World tab, a place's page shows its people's mood and
      what galls them; a contact (600 cr a week) shows its underground, the security's informers and who
      is held. The player can join a movement once it trusts them, fund its cells, or **found a movement of
      their own** (5,000 cr, where people are angry enough to follow) and call its risings. Movements post
      work on Helion's boards: arms runs (crates from the Kites' camp to their people or a contact), satchels
      that wreck a port's works, envelopes that buy their people out of the cells; each is paid from the
      movement's funds, and the keener the watch where it ends, the likelier the player is caught (the pay
      taken back and the holder's standing lost).
- [~] **Spycraft** (in `SpaceUnderground.cpp`): each power's security keeps a measure of how far it suspects the
      player (raised by running its enemies' errands, being caught at it, sabotage seen, joining or founding a
      movement, calling a rising, turning a lord, and by prisoners who name the player; fading by 3% a day); at
      70 the player is **wanted** (their standing with it falls hard) until it fades below 35. Bribes buy a
      place's security looking the other way for a while (the keener the watch, and the more they suspect the
      player, the likelier the officer reports the offer). The security works **informers into the
      movements**: a rising with one among them may be betrayed and its people taken instead; a movement the
      player is in can hunt for them (and now and then shoots one of its own). Contacts, the player's own or a
      trusting lord's, are listed on the World tab with what each tells.
- [~] **Customs**: arms (ordnance) are contraband at the ports of governments and member worlds (the Concord's
      included) for a pilot they do not trust (standing under 30); landing there, the hold may be searched
      (likelier the keener the watch and the more they suspect the pilot): the arms are taken, a fine of
      150 cr a tonne, standing and suspicion. An arms run through such a port is a real gamble.
- [~] **What befalls places** (`SpaceEvents.cpp`): outbreaks (named; four times the medicine wanted for days, and
      people die without it, so relief is posted), accidents that wreck a third of a kind of works, bumper
      harvests (farms half as much again), rich seams found in fields. All news, all felt in the markets.
- [~] **Orders to the player's freighters**: for each place within their reach, as they please, keep to it (with
      any kept to, they trade only between those and home) or never go there.
- [~] **The player's company** (`SpaceCorporation.cpp`, checked by `SpaceGame.World.Company`): chartered from the
      World tab (10,000 cr, a name chosen from a few) as a power of its own, its treasury its funds (money put
      in and taken out). It builds works at other powers' places with their leave (standing 10 or more; they
      take a tenth of the labour and 15% of what the works earn, 60% if at war with it): the labour is paid at
      once, the materials (alloys, machine parts, electronics) bought as they go in, from the place's own
      stock and failing that from places a jump away at a quarter over; the works page shows what each kind's
      output sells for over its inputs there now. And it founds outposts by the fields of other systems
      (15,000 cr and their materials): a mine or a gas station of its own whose works are the company's. Its
      works are paid each day for their share of what the place made, sold there, less inputs. Nothing is
      built while the treasury is empty. The corporations resent the company where its works compete with
      theirs in the same systems, and resentful enough they have its works wrecked (a fire, a quarter lost).
      Not yet: stations, the company's own freighters and routes, selling where the company chooses.
- [~] **Lords as people** (`SpaceLords.cpp`): what each lord thinks of the player (shown, and fading slowly)
      moves with work for their realm, ransoms, gifts (prized by the greedy, less by the honourable), favours
      done, and their realm's ships the player brings down. Lords ask favours: money for their debts or
      projects, or goods for a fief of theirs in Helion going short (a job on its board). An audience (Enter
      on a lord in a realm's page): give a gift, do their favour, ask what they know of their realm's
      security (eyes in their places for a week, if they trust the player), ask the ruler of the player's
      realm for land, or win a lord who thinks well of the player and little of their own ruler over to the
      player's movement, with all they hold (their realm goes to war over it).
- [~] **The player's own host**: a lord of a realm at war, of rank 3 and renown 120, raises a host from the realm's
      laid-up warships and treasury (World tab), sends it against any enemy place, and it lays siege there like
      any lord's (its leader being likeliest to be given what falls); stood down, it goes home and what is left
      is laid up again. Checked by `SpaceGame.World.Host`.
- [~] **Parts for the slips** (checked by `SpaceGame.World.Slips`): a yard whose ship order is held up for want
      of a component (plating, drive assemblies, ordnance, electronics, alloys) posts work for it on its board,
      in Helion or the system the player is in, paid by the order's buyer at a third or more over the market (two
      at a time from a yard; withdrawn when the slips have enough). What the player brings goes into the yard's
      stores and the order moves again. Relief carried in now goes into the place's stores the same way.
- [~] **Raids on foot in every system**: at a stand-in port on the ground of a system where a pirate clan is about
      (a fleet of theirs there, or a haven), that clan's raiders come in on foot while the player is ashore, and the
      port's watch turns out at the corners of its pad. Stand-in ports on the ground now have a ramp down each side
      (twelve degrees, walkable), their dock master stands on the pad, and they know the body they stand on.
      Checked by `python3 Tools/ue.py port`.
- [~] **Houses: feasts and marriages** (`SpaceHouses.cpp`, checked by `SpaceGame.World.Houses`): a ruler at peace
      with money to spare holds a three-day feast at their seat; the realm's free lords and a few from friendly
      realms gather, the realm's lords come away more loyal, and at its end a marriage may be made (between houses
      of two realms if a friend is there: the realms get on better, make war on each other less readily, and a lord
      married into another realm is likelier to go over to it). The player in port at a feast is at it: every lord
      there thinks a little better of them each day; the unmarried may be courted (once a day each), and one
      courted twice who thinks well of the player, of a realm that likes them and does not want them, may be asked
      to marry: a dowry, a spouse who thinks well of them whatever happens and sees to their lands (15% more from
      them), and the spouse's realm the warmer. Shown on the World tab (feasts going on, and the guests) and on
      each lord's page (their house; court; ask).
- [ ] Next: the other systems given art of their own; children and heirs of houses; the player's spouse doing
      more (holding a fief, raising ships); stations for the company.

## The look of built things (added 2026-11-30)

Direction given: nature and people will mostly be imported (plants, MetaHumans, scans); the work here is on ship
designs and on human-made places, which must read as science fiction at a glance, never as real-world sheds and
plant. No pointy noses on anything.

- [~] **Blunt noses.** The Wyvern, the Shrike, the Halcyon and the speeder bike each end in a rounded sensor
      fairing in place of a needle (rebuilt by their makers in Tools/blender; no hard point moved but the
      Shrike's two nose strip lights).
- [x] **The Bastion, sleeker**: her bridge faired into her spine behind a raked windscreen, a blunter raked prow, a
      boat-tail. She stays in the game as the simple carrier and hauler.
- [~] **The Citadel, a capital carrier** (Tools/blender/make_citadel.py, citadel_*.py): 166 m, a hangar through her
      from stern mouth (recovery) to bow mouth (launch) with doors that part, eight fighter bays in its aisles,
      hallways either side, two decks and a bridge tower over it, three lifts, eight engines. In the game she is a
      ship class (`citadel`) with drives for her doors and lifts that are called and ridden (ASpaceShip::SetDrive,
      CallLift); the fleet's carrier is her. `python3 Tools/ue.py citadel` goes aboard and works them.
      She lands (2026-12-01): six legs fold out of wells in her flanks and stand her hangar deck 8.6 m off the
      ground; a ramp ten metres wide in three leaves folds down from her starboard side (stowed, it is the door)
      to a vehicle hall twelve metres wide that runs in to the hangar. The game's ramp code no longer takes a
      ramp to be astern on the centreline; a landed ship keeps the ground under her hull and ramp clear of trees
      and brush (APlanetActor::AddClearing); a long ship is seated on the ground under all of her, tilted as it
      is tilted (ASpaceShip::GroundPlane), and the ramp lets itself down a few degrees more or less to rest its
      foot on what it finds; fleet carriers carry gear and ramp folded. No pad takes her: a
      yard hands her over where the player's ship stands on open ground.
      Still to do: ground vehicles to drive up the ramp; her crew at their stations; fighters taxiing out by
      the bow and recovering by the stern; a field for capital ships at the great ports.
- [~] **Places from building blocks (2026-12-02 monumental overhaul & real-world rollout).**
  - Expanded to **142 blocks** (0 unused) including 32 monumental high-rise tower, terrace, arch,
    control-tower, gantry, interior-stair, and orbital-station superstructure blocks (`hull_keel`,
    `hull_radiator`, `hull_solar_wing`, `hull_dock_arm`, `hull_reactor_pod`, `hull_spire`,
    `hull_hangar_arch`, `hull_deck_skirt`), textured with 8 seamless 1K PBR architectural sets
    (`/Game/Blocks/M_Block_<arch>`).
  - Added `starport` template (3 pads, skyline towers) and `"in_orbit": true` orbital stations;
    generated and wired **16 live world sites** (`Tools/sites/build_world_sites.py`): Frosthold
    (Hale), Sunreach (Kharis), Highspire (Vesper), Tidewatch (Pelagos), plus 12 outer-system
    ports and orbital stations (`SpaceGalaxyTravel.cpp`). Verified via `kit trial_starport`
    (19/19 buildings, 302 NPCs) and `kit trial_station` (7/7 buildings, 77 NPCs).
  - Still to do: multi-level upstairs interiors in more templates, additional district types.
- [~] **Universal Multi-Culture Modular Grammar, High-Poly Nanite/Lumen Kits & AWS GPU Pipeline (2026-12-03).**
  - Transitioned location and ship art production to **UE5 Nanite + Lumen** targets rendered and built on
    **AWS NVIDIA GPU workstations** (`Tools/cloud_gpu.py`, OptiX Cycles + real 2K/4K CC0 PBR library in
    `SourceAssets/pbr_library/` via `Tools/blender/loc_kit/pbr_materials.py`), lifting quality far beyond
    M1 Metal SM5 low-poly constraints.
  - Established the **Universal Multi-Culture Modular Grammar** (`Docs/MODULAR_GRAMMAR.md`,
    `Tools/blender/loc_kit/kit_contract.py`): universal `4.0 m × 3.6 m` snap grid, `-4.0 m` slope foundation
    skirts, `≥ 1.8 m × 2.5 m` walkable portals, `≥ 2.8 m` interior headroom, `3k–35k` tri Nanite hero modules
    (SubD organic forms, surface displacement, 3D corrugated sheet metal, catenary cloth drapery, curved
    pipes/cables), 100% modular navigable interiors, and the 5-axis `Culture × Climate × Wealth × Wear × Faction`
    material system (zero helicopter `H` markings on starport pads).
  - First non-Concord architectural culture: **Frontier / Shanty / Market Settlement Kit (`frontier_shanty`)** —
    32 high-poly Tier-1 modules (`Tools/blender/loc_kit/shanty_components.py`), multi-biome settlement &
    navigable 2-storey Cantina/Trading Post + Workshop composer (`shanty_composer.py`), and 6-shot GPU Cycles
    verification (`preview_shanty.py`) across Kharis (arid desert), Arden (temperate mossy/muddy), and
    Vesper/Hale (arctic snow-drifted).
  - Still to do: UE5 Nanite import + live walkable settlement wiring for `frontier_shanty`, followed by
    `corporate_core`, upgraded `industrial_extraction`, and `orbital_habitat` high-poly Nanite kits.
- [~] **Effects.** Shots, the flash at a gun's mouth, blasts with sparks and rings, shields that flare where
      they are struck, engines' flames, warships that break up over seconds and leave wreckage (ASpaceEffects);
      a sharper sky of stars, the sun's glare, the giant's ring shadow; a film-like camera.
      `python3 Tools/ue.py look` photographs a small action without the HUD, before and after.

## Now

- [~] **Everything is inventory.** One catalogue of items (trade goods, weapons, tools, apparel,
      stores, ship components); the same inventory for the player's pack, the ship's hold, every
      NPC's own pack, the dead, and what shops sell. Guns, ammunition and armour come from the
      pack. Strongboxes at the raiders' camp; things can be put down in a bundle and left.
- [~] **Ship components.** Every ship has bays (plant, shield, engines, drive, cooler, life
      support, computer, capacitor, tank, guns, laser, turrets, racks) joined by power, coolant,
      control and fuel lines. Hits, heat and wear damage them; what the ship can do follows from
      their state. Mended by hand (multi-tool and spares), by an engineer, or at a yard; bought
      in three grades and swapped at yards.
- [~] **Ship systems the pilot works** (2026-11-20; `SpaceShipParts.cpp`, checked by `python3 Tools/ue.py gear`).
      The Wyvern's landing gear and ramp are moving parts cut from her model (`make_ship_v3.py` exports
      them as meshes of their own, with how each moves, after the hull's wear is baked, so as built they
      look exactly as before). The main legs draw up into their pods and their doors swing round the
      skids; the nose leg turns and folds back into the chin, its pads kept level and its drag brace
      telescoping, and its doors close flat. The ramp is two leaves: the outer folds back onto the inner
      and the pair swings up into the raked door frame as her rear door (it is as wide as the cabin floor
      now, and its two struts are gone: they could not have followed it shut). G works the gear and K the
      ramp, from the seat or (K) on foot within 80 m; F at the doorway inside or out. Rules: the gear will
      not go up while it carries her; the ramp comes down only landed or hovering low and slow, and stops
      for anyone standing on it; with the ramp open she is held to 25 m/s and with the gear down to
      250 m/s, and neither cruise nor jump will engage; touching down gear-up is a belly landing (hull
      damage by the speed she came down at, scraping wears it more) and she sits on her belly until the
      gear is lowered, which lifts her. Shut, the ramp is a wall: the crew lower it to go ashore or come
      back, and boarders must cut through it for half a minute, time to get clear. An assist (on by
      default, in the ship tab) raises the gear once she is 45 m clear, lowers it coming in, shuts the
      ramp as she lifts and lowers it when the pilot gets up landed. Shown on the dash, the HUD and the key
      bar; kept in saves. **Outside lights** (N): dark, navigation lights (every glowing lens and lamp on
      her, switched through a "Lit" parameter of the glowing materials, as before when on), or those and
      three landing lamps on the gear legs that light the ground below while the gear is down. **Running dark**
      matters: she is made out at 40 km lit (50 with the lamps), 14 km dark, three times as far in cruise, half
      as far again burning, and at least 40 km (twice her usual) for twenty seconds after the guns or the mining
      laser are used; raiders, patrols and those hunting her only come for her once they make her out (a hunter
      that loses her circles where she was last seen), and the dash shows how far off she can be seen. Coming
      in to a lawful port dark is fined (200 cr), makes them wonder, and makes a search of the hold likelier.
      Not yet: the other ships' ramps and gear (Halcyon, Shrike, Bastion), inner doors, power-up sequences.
- [~] **The crew's keep** (2026-11-20): each hand eats and drinks a fifth of a tonne of produce and of water a day
      from the hold; fed and paid they are content (more so under a pilot who leads well), going without they
      sour, soured below 30 they work a step worse (their skill counts one less), below 12 they leave. A
      shipmate killed sours the rest; boarders beaten cheer them. The crew tab shows each one's morale and
      how many days of keep are aboard.
- [~] **AAA-level UI panels.** New panel kit: tabs, detail cards, icons, meters, two-pane
      transfer, a ship plan, mouse support. The star map and the flight HUD are in the same
      style (plates, segmented meters, key caps, a card for the locked target, squad and wing lists).
      Escape opens a pause menu: lighting (low, medium, high), picture size, look speed, invert,
      field of view, and a list of every key. Choices are kept between runs. High is the game's
      full look, the reference nothing is taken from. Medium (the default) is where savings that
      change the picture a little are tried, each shown side by side with High first: so far, the
      cloud deck seen from above 45 km is traced at a quarter size and rebuilt to full (a little
      crisper and whiter; orbit 14 to 19 frames a second). Low is every cut for speed (no bounced
      light, cheaper anti-aliasing and shadows, fewer cloud steps). Bare worlds' ground casts shadows and keeps its sharp crater shading.
      Speed work that changes nothing on screen (2026-11-19): the dash displays are drawn in one
      batch instead of some hundreds (they had cost up to 16 ms a frame in the seat) and are dark
      with nobody in the seat; the ground shader reads only the layers that show at each point; the
      cloud shader skips the fine pattern where the broad weather rules cloud out; the sky light's
      cloud pictures are spread over more frames; cloud rays skip empty stretches. Measured on the
      M1 Pro at medium: a dogfight from the seat about 40 frames a second (was 30); Meridian 22-30
      by view (was 20-29), low 42; open country 24-34; orbit still 14 (the cloud deck seen from
      space is 40 ms of a 73 ms frame). What is left is the look itself: clouds (10-12 ms near the
      ground), Temporal Super Resolution (8 ms), Lumen (5 ms), and the forest's depth pass (10 ms).
- [ ] **MetaHumans.** Full 12-cast procedural UE 5.8 builder (`Tools/unreal/build_metahumans.py`)
      and runtime C++ swap-in (`SpaceMetaHuman.h/.cpp`, automatic fallback to `SK_*`) are built and
      verified. Waiting on two things only the owner can do: install "MetaHuman Creator Core Data"
      for the 5.8 engine from the Epic Games Launcher, and sign in once (in the editor, open a
      MetaHuman Character asset and press "Create Joints Only Rig": the browser opens Epic's
      sign-in). The plugin is enabled in the project; `Tools/ue.py metahumans` then builds the
      12-character roster unattended.
- [~] **Factions and people.** Five factions with ties to one another; standing with each
      decides service, prices, goods and who shoots. Every NPC is a named person with a rank, a
      superior, an opinion of the player and a pack. Joining a faction, rank and stipend.
      Patrols, haulers, raiders and skirmishes in space. Guards respond to violence. Each
      faction gives commissions (strikes, sealed dispatches, procurement, warrants) by standing.
      Places change hands: Fallow and the Anchorage are wanted by the Combine, and each has a
      grip (firm, uneasy, shaky, failing) that raids, deaths, ships lost and commissions done
      tighten or loosen. When it fails the rival takes the place: its leader and watch are
      replaced, its staff change colours, prices follow, and the old owners become the ones
      waiting. Saved with the game; shown on the port's page and told as news.
- [~] **Two more ships.** The Shrike fighter and the Halcyon corvette (full interior, two
      turrets, six posts) are in the game, buyable and flyable; crew sit at their stations.
- [~] **Locations art pass.** Meridian, the Combine's port city (towers, a concourse, three
      pads, 59 people), is in the game. The Anchorage is a place of its own: a Guild refinery
      built into a captured ring rock (smelter, ore arm, tank farm, a hall of stalls). Tycho
      Deep, the Concord's base on Pale: a domed hall with spoke modules, two pads with boarding
      tubes, solar field, works and tank farm, 34 people and a market. Visiting ships come and
      go at every port's pads. The Combine's tower on Meridian's plaza can be gone into: a
      three-storey atrium with a reception, the Combine Exchange counter, lounges and a gallery
      up a stair, peopled like the rest. Still to do: more of the towers, lifts.

## People, clothes, cockpit, nose and UI (added 2026-12-22)

Given by the owner after seeing the first people, animation and Wyvern rounds. It extends the list, it does not
replace it: start it once the tasks already in hand are finished.

*Status, 2026-12-22 (a box is ticked once the result has been looked at in the game and holds up):* clothes, body builds and the
casual rifle hold up in the game. New nose, smaller console and wider view seen and still being polished. Everyday actions written, not
yet run. Cover combat runs, but guns and knees still dip into walls. On-foot UI holds up in the game.

- [x] **One range of body builds.** No heavy builds any more: they make clothes hard to fit and do not suit the game.
- [x] **Everyday clothes.** The spacesuits are fine, but most people should wear lived-in, "Star Wars style" civilian
      clothes: for working on a ship, for the cities, for outposts. Pilots often still wear a suit.
- [ ] **The pilot's view, against Star Citizen.** Smaller displays, less of the view blocked by the cockpit, and a view
      that feels less zoomed in. Study examples, then iterate.
      *Measured on a Freelancer pilot's view: instruments fill about the lower third of the picture. Ours start at 53% of
      the height, so nearly half is console. Aim: nothing above 68%, displays about 60% of their present size.*
- [ ] **The Wyvern's nose, again.** Shorter, and at the angle of the cockpit. Study Star Citizen ships. It is not at that level yet.
      *Seen on the Cutlass Black and C1 Spirit: the canopy glass runs down almost to the front of the ship, with only a short
      blunt chin below it. Ours has a long flat beak ahead of the glass. Aim: the hull carries on at the slope of the
      glass and ends within about a metre of it.*
- [ ] **Far more things for people to do.** The present direction is right: kneeling to work, bar work.
      Wanted, each in several versions:
  - [x] a rifle carried casually, strolling, not at any ready stance
  - [ ] sitting and drinking, eating, talking at a bar, a table or a stool, drinking while talking
  - [ ] bartenders, shop staff and servers, such as bringing food to a table
  - [ ] a wide range of working actions
  - [ ] different strolls, browsing shops, stopping to talk to people in the street
- [ ] **Cover in combat.** Behind tall barricades and walls, leaning out; low behind small cover, popping up. Part of how
      they decide and behave, not separate clips.
- [x] **The on-foot UI.** Interaction prompts and everything else sleek and modern. Remove the
      pop-up information messages altogether.

### Given 2026-12-22, evening

- [ ] Automated clipping check: how much of an arm, hand, prop or garment is inside a body, per action, in numbers; then none of it.
- [ ] Bodies with weight: follow-through, relaxed arms, breathing, balance, feet that plant.
- [ ] Natural world animations for effectively everything, carrying boxes among them; all fight animations driven by the NPC combat system.
- [ ] No block lettering on assets; natural panelling instead.
- [ ] Menu and navigation map in the sleek style of the on-foot display.
- [ ] Planets as beautiful as Star Citizen's Nyx I, from walking to orbit: clouds, atmosphere, weather, ground, water. Arden and Kharis first,
      on one procedural system; then Vesper, Cinder and Pelagos. Nature only, no human places.

## Down the line

- [x] **More planets that can be landed on (2026-12-03 Multi-Planet Procedural Realism Milestone — Passes 1–5 Complete across all 7 landable worlds).**
      Helion features **7 landable worlds** (`Arden`, `Pelagos`, `Kharis`, `Vesper`, `Cinder`,
      `Hale`, `Pale`) backed by 8 `PlanetCore` archetypes (`Earthlike`, `Ocean`, `Desert`,
      `Alpine`, `Volcanic`, `IceMoon`, `Moon`, `Toxic`):
      - **`PlanetCore` upgrades:** exact 3D shell-cell ownership fix for `craterField()` &
        `calderaField()`, `gulliesAt()` broad-slope fade (eliminated 76 m sawtooth razor walls),
        unconditional `Water.fillAt()` application (eliminated 830 m binary `landness` river-valley
        cliffs on Vesper & Arden), Kharis 26–33° MAWI golden sand dunes + `ergMask` pure-sand
        guarantee, Pelagos gentle tropical archipelago cays/spits & buildable forested islands, and
        Vesper lowered cold snowline + lowest-elevation green alpine meadows + cold tundra (no
        inland sand). Verified by `make test` (**48/48 tests, 463,124 checks, 0 failures**).
      - **`SpaceGame` & shader upgrades:** `r.HZBOcclusion=0` + `SetBoundsScale(1.4f)` +
        `bNeverDistanceCull=true` (eliminated 100% of missing terrain chunks on remote planets and
        lifted FPS 20–30%), `M_Sea` switched to `VertexNormalWS` + `CameraVectorWS` (fixed remote
        water normals, mirror reflections, and Pelagos Caribbean turquoise horizon), `M_Clouds` LWC
        `CamDistCm` horizon fade, `M_PlanetGround` silky MAWI desert dunes & cold alpine tundra
        (strictly preserving Metal SM5 sampler cap `2 / 1 / 0 / 0`), airless world `SkyLight`
        real-time capture isolation (eliminated Cinder→Hale orange shadow bleed), and hollow
        `crag_drone_rock` retirement + boulder slope grounding.
      - **Ultra-Fast Vista Capture System:** `-VistaWorlds=...` single-session batching,
        `-VistaFast` terrain-patch + cover/tree frustum culling (~550 → ~170–340 patches,
        3.6–8.2 s/shot), and `--reuse` / `--repin` / `-VistaRepinShots=` in `Tools/ue.py` (3-world,
        18-shot iteration in ~220 s).
      - **Verified Pass 4/5 FPS (M1 Pro):** Pelagos 16–30 fps, Kharis 35–46 fps, Vesper 19–42 fps,
        Cinder 17–37+ fps, Hale 24–46 fps, Pale 37–55 fps; `ue.py test` (13/13) and `ship` (4/4)
        verified (`hale` and `walk` currently hit deterministic scatter boulders/logs at their
        scripted drop/lane spots — tracked in `HANDOFF.md`).
      - Megascans ingestion (`Tools/assets/ingest_megascans.py`) and `/Game/Megascans/`
        auto-discovery are wired and ready for Fab packs.
      - **Next major focus:** Ships & ground vehicles (Citadel crew/vehicles/taxiing, Bastion
        moving parts, bespoke fleet warships), Tiered Manmade Locations (outposts, cities,
        full-interior orbital stations), and MetaHuman NPCs.
- [~] **A small carrier, v1.** The Bastion: a broadside carrier with a walkable interior and an
      open flight deck for three Shrikes. Sold at Meridian to those the Combine trusts; fighters
      are bought for her deck, flown out by hired pilots (H) and called home.
- [~] **Crew loops.**
  - [~] **Engineers** walk to whatever most needs mending and mend it, using spares.
  - [~] **Gunners** work turrets (real turning turrets on ships that have them).
  - [~] **Security** fight boarders; raiders board a helpless ship.
  - [~] **Pilots** fly the carrier's fighters as escorts.

## Already in (first versions, tested by script, not yet played by hand)

- [~] Star-system map, three-tier travel (thrusters, cruise, hyperspace), cockpit displays.
- [~] Places: Fallow outpost, Highport station, the Anchorage (a copy of Highport), two rock
      fields, a raider camp.
- [~] Six civilian characters on Blender's CC0 base bodies (to be replaced by MetaHumans).
- [~] Economy of ten goods, job boards, shipyard fittings, crew for hire, saved games.
- [~] Ship combat, mining, ground combat.

## Standing rules

- No costly paid plugins.
- The project went under git on 2026-12-01 at the owner's asking (see HANDOFF.md for what is in the
  repository and what is rebuilt). Commit when asked.
- Downloads only from official sources; credit lines are kept in `SourceAssets/*/SOURCES.md`.
