#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PlanetTypes.h"
#include "SpaceEconomy.h"
#include "SpaceGuestStay.h"
#include "SpaceArcadeCard.h"
#include "SpaceStreetBook.h"
#include "SpaceGuestPause.h"
#include "SpaceGuestRoute.h"
#include "SpaceFactions.h"
#include "SpaceWorld.h"
#include "SpaceSkills.h"
#include "SpaceSurvey.h"
#include "SpaceItems.h"
#include "SpaceMenu.h"
#include "SpaceSystem.h"
#include "SpaceShipExterior.h"
#include "SpaceGameMode.generated.h"

class ACameraActor;
class ADirectionalLight;
class AExponentialHeightFog;
class ASpaceBike;
class ASpaceSky;
class UTexture2D;
class APlanetActor;
class ASkyAtmosphere;
class ASkyLight;
class ASpaceCharacter;
class ASpaceCrate;
class ASpaceFlightPawn;
class ASpaceShip;
class ASpaceSite;
class ASpaceBattle;
class ASpaceRocks;

/**
 * Builds the whole scene in code: planet, sun, atmosphere and sky light. There is no saved level;
 * the game starts on the engine's empty map and this class spawns everything.
 *
 * It also takes screenshots without anyone at the keyboard, so the result can be checked from the
 * terminal:
 *
 *   -PlanetShots="ground:60:-6:0;low:900:-32:0;orbit:1600000:0:0"   name:altitude m:pitch deg:heading deg
 *   -PlanetShots="beach:2:-4:0:coast"   a fifth part takes the shot somewhere else than the
 *                                       site: "coast" or "river" from the nearest sea shore or
 *                                       river bank (heading 0 then faces the water), "mountain"
 *                                       or "arid" from the first such country found
 *   -PlanetShotDir=/absolute/folder
 *
 * A pitch of 0 at more than 20 km looks straight down at the planet. After the last shot the game
 * exits. Without -PlanetShots the player gets a free-flying camera (see SpaceFlightPawn.h); G sets
 * them down on foot where they are (see SpaceCharacter.h), and G again takes off. A ship stands
 * parked near the start (see SpaceShip.h): walk up its ramp and press F by the pilot's seat.
 *
 *   -PlanetWalk=32      put the player on foot and have a script walk, run, jump, shoot a crate
 *                       and carry it, for that many seconds, logging whether each part worked.
 *
 *   -PlanetShipTest=1   a scripted player walks up the ship's ramp, sits in the pilot's seat, takes
 *                       off and climbs, then leaves the seat and walks about the cabin in flight.
 *
 *   -PlanetDescent=40   fly the camera from 250 km up down to head height in that many seconds,
 *                       saving a picture every tenth of the way and logging the slowest frame of
 *                       each stretch: the check that space-to-ground is one unbroken flight.
 */
UCLASS()
class SPACEGAME_API ASpaceGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	/** The picture of the whole planet for the ship's map (longitude across, latitude down), once it is ready. */
	UTexture2D* PlanetMap() const { return MapTexture; }
	/** Where the sun stands, metres from the planet's centre. */
	const planet::Vec3d& SunPlace() const { return SunPlanetM; }

	ASpaceGameMode();

	// --- trade, jobs and the menu (SpaceServices.cpp) -----------------------------------

	/** Whether the game's menu is up: while it is, the keys are its own and nothing else moves. */
	static bool IsMenuOpen(const UObject* WorldContext);
	FSpaceEconomy& Books() { return Economy; }
	const FSpaceEconomy& Books() const { return Economy; }
	const FSpaceGuestStay& Guest() const { return Stay; }
	const FSpaceArcadeCard& ArcadeCard() const { return GalleryCard; }
	const FSpaceGuestPause& RoomUse() const { return GuestPause; }
	const FSpaceInventory* LeftLuggage(int32 Address) const { return GuestBags.Find(Address); }
	/** Ring the desk bell or use the travel case and the photographic equipment. */
	bool VisitGuestHouse(class ASpaceSite& Where, int32 Address, int32 Task);
	/** The factions, how the player stands with each, and everyone who can be met. */
	FSpaceFactions& Politics() { return Factions; }
	const FSpaceFactions& Politics() const { return Factions; }
	/** The world going on by itself: places, works, fleets, lords and realms (see FSpaceWorld). */
	FSpaceWorld& Living() { return Sim; }
	const FSpaceWorld& Living() const { return Sim; }
	const FSpaceSystem& Places() const { return System; }
	/** What the player has got better at by doing it. */
	FSpaceSkills& Skills() { return Skill; }
	const FSpaceSkills& Skills() const { return Skill; }
	bool IsPlayerCharacter(const class ASpaceCharacter* Who) const;
	/** The player's skills page (the books' Skills tab). */
	void SkillsPage(FSpaceMenuPage& Page);
	/** What the player carries on their own person. */
	FSpaceInventory& Pack() { return PlayerPack; }
	SpaceSurvey::FBook& Surveys() { return SurveyBook; }
	const SpaceSurvey::FBook& Surveys() const { return SurveyBook; }
	const FSpaceInventory& Pack() const { return PlayerPack; }
	/**
	 * Fits a component from the catalogue into a bay of the ship. At a yard (bCharge) it is paid
	 * for, less what the old one fetches; otherwise it is simply done. False if it does not fit or
	 * cannot be afforded.
	 */
	bool FitComponent(int32 Place, int32 Bay, int32 Item, bool bCharge = true);
	/** A ship the player owns but is not flying: laid up at a port with everything aboard her. */
	struct FKeptShip
	{
		FString Class;
		int32 Place = -1;
		double Fuel = 1.0;
		double Hull = 1.0;
		TSharedPtr<FJsonObject> Machinery;
		TSharedPtr<FJsonObject> Cargo;
		FString Pilot;   // one of the crew who flies her on the player's wing, if anyone does
	};
	/** Puts one of the crew's pilots in a laid-up fighter, to fly on the player's wing; or stands them down (an empty name). */
	bool SetWingPilot(int32 Index, const FString& Pilot);
	/** A pilot of the crew with no ship to fly, or an empty name. */
	FString FreePilot() const;
	const TArray<FKeptShip>& Hangar() const { return LaidUp; }
	/** What a class of ship costs the player at a place, and whether its yard will sell one to them. */
	int32 ShipPrice(int32 Place, const FString& ClassId) const;
	FString CannotBuyShip(int32 Place, const FString& ClassId) const;
	/** Whether the pad the ship stands on has room for a ship of a class. */
	bool PadTakes(const FString& ClassId) const;
	/** Buys a ship of a class at a port: the one being flown is laid up there, and the new one stands in her place. */
	bool BuyShip(int32 Place, const FString& ClassId, bool bCharge = true);
	/** Brings a laid-up ship out at the port where she lies; the one being flown is laid up in her stead. */
	bool BringOut(int32 Index);
	/** What a component costs the player at a place, and what the yard gives for the one that comes out. */
	int32 ComponentPrice(int32 Place, int32 Item) const;
	int32 TradeIn(int32 Bay) const;
	FSpaceMenu& Menu() { return MenuStack; }
	const FSpaceMenu& Menu() const { return MenuStack; }
	/** Behind an open page the world goes out of focus. (Called with every picture, so it works with the clock stopped too.) */
	void SoftenBehindMenu() const;
	bool HasServices(const int32 Place) const { return Economy.MarketAt(Place) != nullptr; }
	/** Opens a port's services; Role is whose business to go straight to ("trader", "dock_master", "mechanic", "bartender"), or empty. */
	void OpenServices(int32 Place, const FString& Role);
	void OpenLedger();
	/** Open the same two-way transfer from the pack page or a ship locker. */
	void OpenShipStore();
	/** The Escape menu: the game stands still behind it. */
	void OpenPause();
	/** Opens a word with someone: who they are, what they think of the player, and what can be done with them. */
	void OpenTalk(int32 PersonId);
	void BeginDialogue(class ASpaceNpc* Speaker, const FString& Opening, bool bCounter, bool bCrew);
	void FrameDialogue(float DeltaSeconds, struct FMinimalViewInfo& View);
	SpaceHandGame::FThrow HandThrow(const AActor* Actor, FVector& ToPartnerCm) const;
	void DrawLocalGuide(const struct FSpacePaint& Paint, float Width) const;
	void DrawFlightCamera(const struct FSpacePaint& Paint, float Width) const;
	const TCHAR* FlightCameraRemark(const ASpaceNpc& Who);
	void DrawStreetTalk(const struct FSpacePaint& Paint, float Width) const;
	void DrawHeardAtHelm(const struct FSpacePaint& Paint, float Width) const;
	/** Opens what someone has on them, to take from (the dead) or pass things to and fro (crew). */
	void OpenPack(int32 PersonId, bool bTrade);
	/** The player's own character, whether they are on their feet or sat at a ship's helm. */
	ASpaceCharacter* PlayerCharacter() const { return Walker; }
	/** Those of the crew who are out on foot with the pilot, or told to come. */
	TArray<class ASpaceNpc*> Followers() const;
	/** A shot, or something as loud: everyone within hearing is told of it (the armed look to it, the rest run). */
	void Noise(const FVector& AtCm, AActor* By, double RangeCm);
	/** Raiders come in on a place on foot; its watch turns out to meet them. Returns how many came. */
	int32 StartGroundRaid(class ASpaceSite* Where, int32 Count);
	/** The same at a stand-in port of another system, by a pirate clan of that system's. */
	int32 StartGreyboxRaid(const class ASpaceGreybox* Where, int32 Count, ESpaceFaction Clan);
	bool IsRaidOn() const { return RaidPlace >= 0; }
	/** Opens a strongbox or a bundle on the ground, to pass things to and fro. */
	void OpenStore(class ASpaceStore* Store);
	/** Puts a bundle down at the player's feet and opens it: how things are left behind. */
	void PutDown();
	/** The player has hurt or killed someone. */
	void PersonHurt(int32 PersonId, bool bKilled);
	/** Shots fired where there are people: for a while the watch at a place are out for whoever did it. */
	void RaiseAlarm(int32 Place, double Seconds);
	bool IsAlarmed(int32 Place) const;
	/** A carrier's fighters: how many she has aboard or out, sending out those there are pilots for, and calling them home. */
	int32 FightersOwned() const { return DeckFighters; }
	int32 LaunchFighters();
	void RecallFighters();
	/** Buys a fighter for the flight deck at a port; false if there is no bay free or no money. */
	bool BuyDeckFighter(int32 Place);
	/** Puts raiders aboard the player's ship, to be fought through her. */
	void StartBoarding(int32 Count, ESpaceFaction Faction = ESpaceFaction::Kites, int32 Grade = 1);
	/** How many of her own the player's ship can send to board another (her security, on their feet and fit). */
	int32 PartyAvailable() const;
	/** Sends them across in the boat to a disabled warship, for a side of a fleet battle; false if they cannot go. */
	bool SendBoardingParty(class ASpaceWarship* Prize, int32 Side);
	/** The captain goes across with her boarding party herself, and leads it on foot through the prize's decks (Y). */
	bool bLeadBoarding = false;
	bool IsLeadingBoarding() const { return Action.bOn; }
	/** The player's boarding party, while it is away: the names, and where. */
	const TArray<FString>& PartyAway() const { return AwayParty; }
	const TArray<TObjectPtr<class ASpaceNpc>>& BoardingParty() const { return Boarders; }

	// --- the ship's company against boarders (SpaceAboard.cpp) --------------------------------------
	/** The captain's orders to the whole ship's company in a fight aboard (Y). */
	enum class ECompanyOrder : uint8 { OwnJudgement, Repel, HoldBridge, HoldEngines, GuardHold, OnMe, Count };
	void OrderCompany(ECompanyOrder Order);
	ECompanyOrder CompanyOrder() const { return CompanyOrders; }
	static const TCHAR* CompanyOrderName(ECompanyOrder Order);
	/** The captain's word to her engineers: what kind of machinery they see to first (Count: whatever matters most). */
	ESpaceBay RepairFirst = ESpaceBay::Count;
	/** The captain's word to whoever has the helm while she is away from the seat. */
	enum class EHelmOrder : uint8 { Steady, Evade, Close, BreakOff, Count };
	EHelmOrder HelmOrders = EHelmOrder::Steady;
	static const TCHAR* HelmOrderName(EHelmOrder Order);
	/** Who has the helm (one of the crew in the pilot's seat), if anyone. */
	class ASpaceNpc* AtTheHelm() const { return Helmsman.Get(); }
	/** At action stations: boarders aboard on their feet, or cutting their way in. */
	bool IsAtActionStations() const { return bActionStations; }
	/** Takes someone who has given up (or is down and patched) prisoner: into the brig, kept with the game. */
	void TakePrisoner(class ASpaceNpc* Who);
	/** The prisoners in the brig. */
	TArray<int32> Prisoners() const;
	/** What the boarders came for, in a few words; and how they stand. */
	FString BoardersAim() const;
	bool AreBoardersBroken() const { return Party.bBroken; }
	int32 BoardersStarted() const { return Party.Started; }
	/** A line for the HUD while something is happening aboard (action stations, boarders, fires, a party away); empty if nothing. */
	FString AboardStatus() const;
	/** Opens the ship's company page (Y). */
	void OpenShipsCompany();
	/** The people of the ship's company aboard just now (crew who are not dead). */
	TArray<class ASpaceNpc*> CompanyAboard() const;
	class ASpaceBattle* Fight() const { return Battle; }
	/** The ship the player owns and flies. */
	ASpaceShip* PlayerShip() const { return Ship; }
	void ReturnedFromFlight(ASpaceNpc& Who, double MaximumM);
	class APlanetActor* World() const { return Planet; }
	/** The world whose ground is nearest a place: the home world, or the moon for anything close to it. */
	class APlanetActor* BodyAt(const FVector& WorldCm) const;
	/** Actual deck normal inside an orbital station's gravity field, zero elsewhere. */
	FVector StationUpAt(const FVector& PositionCm) const;
	struct FSpaceShuttle* StarlingPost() const { return StarlingRoute.Get(); }
	class APlanetActor* Moon() const { return MoonPlanet; }
	class APlanetActor* Scorched() const { return CinderPlanet; }
	class APlanetActor* IceMoon() const { return HalePlanet; }
	/** A clump of lumenite has been cut right out: it does not come back. */
	void OutcropCutOut(int64 Cell) { OutcropsCut.Add(Cell); }
	int32 OutcropsStanding() const { return Outcrops.Num(); }
	/** The clump nearest a place, if any stands within reach. */
	class ASpaceOutcrop* OutcropNear(const FVector& WorldCm, double ReachCm) const;
	/** A line across the top of the view for a few seconds: a job done, wages paid, raiders sighted. */
	void Announce(const FString& Words);
	/** Something for the system to talk about (FSpaceFactions::Report), with the hour it happened. */
	void Rumour(const FString& Line, int32 Place = -1, bool bPlayers = false);
	/** The name of the place nearest somewhere in the world, for telling where a thing happened. */
	FString PlaceNear(const FVector& WorldCm, int32* OutPlace = nullptr) const;
	/** A place's name as it is said rather than as it is painted on the pad: "Tycho Deep" for "TYCHO DEEP". */
	FString Spoken(int32 Place) const;
	/** The contested place a thing that happened near somewhere tells on, or -1. */
	int32 HoldNear(int32 Place) const;
	/** Places changing hands, and holds loosening and tightening: said, and the new people put in. */
	void TickHolds();
	const FString& Banner() const { return BannerText; }
	double BannerFresh() const;
	FString BooksStatus() const;
	/** The port the ship is standing at, or -1. */
	int32 DockedPlace() const;

	virtual void StartPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	struct FShot
	{
		FString Name;
		double AltitudeM = 60.0;
		double PitchDeg = -6.0;
		double HeadingDeg = 0.0;
		bool bCoast = false;
		bool bRiver = false;
		FString Country; // "mountain" or "arid": take the shot from the first such place found
	};

	enum class EShotPhase : uint8
	{
		Setup,
		Settling,
		Saving,
		Finished,
	};

	void SpawnSky();
	void FitAtmosphere(double RadiusM);
	/** Relocates and reconfigures atmosphere and volumetric clouds to match whichever planet the camera is near. */
	void ApplyWorldEnvironment(const APlanetActor* ActiveWorld);
	/** Updates spherical-planet ground-hugging valley mist from the active world and camera altitude. */
	void UpdateValleyFog(const APlanetActor* ActiveWorld, const FVector& ViewCmNow, double ActiveAltM, double Showers, double SunGain);
	double UpdatePrecipitation(const APlanetActor* Body, const FVector& ViewCm, const FVector& ToSun, double Dt);
	FString DescribePrecipitation() const;
	double CoverPressure() const;
	int32 CoverContacts() const;
	bool CheckWeatherView(int32 ViewId) const;
	TSharedPtr<struct FSpacePrecipitation> Precipitation;
	void ApplyShot(const FShot& Shot);

	/** The nearest spot to FromDir, heading Toward, that is open ground and not inside a tree or the sea. */
	planet::Vec3d FindClearing(const planet::Vec3d& FromDir, const planet::Vec3d& Toward, double ClearM = 14.0) const;
	void TickShots();

	/** The nearest shore to the site: a point on land a few metres above the sea, and the level direction out to sea. */
	bool FindCoast(planet::Vec3d& OutDir, planet::Vec3d& OutSeaward) const;

	/** Somewhere in the mountains, or in dry country. */
	bool FindCountry(const FString& Kind, planet::Vec3d& OutDir) const;

	/** The nearest river bank to the site, and the level direction from it to the water. */
	bool FindRiver(planet::Vec3d& OutDir, planet::Vec3d& OutTowardWater) const;
	void TickDescent(float DeltaSeconds);
	void TickWalk(float DeltaSeconds);
	bool StandingReady(float DeltaSeconds, const TCHAR* Test);
	void TickShipTest(float DeltaSeconds);
	void TickSpaceTest(float DeltaSeconds);
	void BeginRaiderAirTest();
	void TickRaiderAirTest(float DeltaSeconds);
	void TickRaiderPadTest(float DeltaSeconds);
	void TickRaiderHelmTest(float DeltaSeconds);
	void TickRaiderCourseTest(float DeltaSeconds);
	void TickRaiderCabinTest(float DeltaSeconds);
	void TickRaiderDeckTest(float DeltaSeconds);
	void TickRaiderFitterTest(float DeltaSeconds);
	void TickRaiderGlassTest(float DeltaSeconds);
	void TickRaiderTouchdownTest(float DeltaSeconds);
	void TickRaiderSeatTest(float DeltaSeconds);
	void TickRaiderTerrainTest(float DeltaSeconds);
	void TickRaiderCourierTest(float DeltaSeconds);
	void TickRaiderEntryTest(float DeltaSeconds);
	void TickRaiderTransitTest(float DeltaSeconds);
	void TickRaiderFieldTest(float DeltaSeconds);
	void TickRaiderPortraitTest(float DeltaSeconds);
	TSharedPtr<struct FRaiderAirRun> RaiderAirRun;
	void TickBikeTest(float DeltaSeconds);
	void TickPlacesTest(float DeltaSeconds);
	/** Builds the places that have been made: levels the outpost's ground and stands it there, and hangs the station over the planet. */
	void SetUpPlaces();
	/** The flattest dry open ground near the site: where the outpost stands. */
	planet::Vec3d FindOutpostGround() const;
	/** Starts the player on foot at the outpost, the ship on its pad and the bike beside it. False if there is no outpost. */
	bool StartAtOutpost();
	void StartPlanetMap();
	void FinishPlanetMap();
	void SpawnShip(const planet::Vec3d& GroundDir, const planet::Vec3d& Heading);

	/** Puts the player on foot at a point on the ground, with a few crates and a lamp nearby the first time. */
	void StartWalking(const planet::Vec3d& GroundDir, const planet::Vec3d& Heading);
	void StopWalking();
	ASpaceCrate* SpawnCrate(const planet::Vec3d& GroundDir, double AboveGroundM);

	UPROPERTY()
	TObjectPtr<APlanetActor> Planet;

	/** Pale, the moon: a world of its own that can be landed on, drawn while anything is near it. */
	UPROPERTY()
	TObjectPtr<APlanetActor> MoonPlanet;

	/** Cinder, the scorched inner world: bare black stone under a sun twice the size. */
	UPROPERTY()
	TObjectPtr<APlanetActor> CinderPlanet;

	/** Hale, the giant's ice moon: white ground, blue in its hollows, light underfoot. */
	UPROPERTY()
	TObjectPtr<APlanetActor> HalePlanet;

	/** All non-home landable worlds in the current star system, keyed by FSpaceSystem place index. */
	UPROPERTY()
	TMap<int32, TObjectPtr<APlanetActor>> LandableWorlds;

	/** The worlds besides the home one that have ground of their own. */
	TArray<APlanetActor*> OtherWorlds() const;

	// Lumenite on Cinder: clumps of it stand here and there on the ground, the same ones every time, and are
	// put there (and taken away again) as the pilot comes and goes.
	UPROPERTY()
	TMap<int64, TObjectPtr<class ASpaceOutcrop>> Outcrops;
	TSet<int64> OutcropsCut;
	double OutcropClock = 0.0;
	void TickOutcrops(float DeltaSeconds);

	/** The camera's exposure, which the game leans on where the engine's own metering is fooled (a black sky over bright dust). */
	UPROPERTY()
	TObjectPtr<class APostProcessVolume> ExposureVolume;
	double GlareNow = 0.0;

	UPROPERTY()
	TObjectPtr<ADirectionalLight> Sun;
	/** Out in space, a faint light from the side away from the sun: the glow of the sky, the planet and the sun's own
	 *  light off everything about, which there is nothing else to stand for, so that a hull's shaded side is dark and not a hole. */
	UPROPERTY()
	TObjectPtr<ADirectionalLight> Fill;

	/** Arden's moon, from its true position and phase above the local horizon. */
	UPROPERTY()
	TObjectPtr<ADirectionalLight> PaleLight;

	/** The speeder bike, parked by the ship. */
	UPROPERTY()
	TObjectPtr<ASpaceBike> Bike;

	/** Stars and the sun's own body. */
	UPROPERTY()
	TObjectPtr<ASpaceSky> Sky;

	/** Where the sun is, metres from the planet's centre. */
	planet::Vec3d SunPlanetM;

	/** The star system: every place a ship can be sent to. */
	FSpaceSystem System;

	// The pages of the menu (SpacePanels.cpp).
	void ServicePage(FSpaceMenuPage& Page, int32 Place);
	void BooksPage(FSpaceMenuPage& Page);
	void ContactsPage(FSpaceMenuPage& Page);
	void OfferDirectLine(FSpaceMenuPage& Page);
	void CallPage(FSpaceMenuPage& Page);
	void CallPerson(int32 Id);
	enum class ECallQuestion : uint8 { Answer, Shift, Where, Meet, Work, Market, Fly, ComeAboard, Offboard, Flight, Photograph, SeePrint };
	bool CanInviteForFlight(const ASpaceNpc& Local) const;
	TWeakObjectPtr<ASpaceNpc> FlightGuest;
	const TCHAR* InviteForFlight(ASpaceNpc& Local, bool bInPerson);
	TSharedPtr<struct FSpaceFlightAlbum> FlightAlbum;
	void TickFlightCamera(double Dt);
	bool ReleaseShutter();
	bool AskForPicture(ASpaceNpc& Guest);
	void FileFlightPicture(FSpacePerson& Person);
	bool CanSeePicture(int32 Id) const;
	bool PhotoRequested() const;
	void ShowPicture(FSpaceMenuPage& Page, int32 Id);
	const TCHAR* PictureReply(int32 Id) const;
	ASpaceNpc* InvitedGuest(int32 Id) const;
	void AskOnLine(ECallQuestion Question);
	bool CanExchangeLine(const FSpacePerson& Who, const ASpaceNpc& With) const;
	void TickCalls();
	void EndCall();
	bool ReceivingLine() const;
	bool ListeningToCall(double Pause = 0.) const;
	bool TakesCalls(const FSpacePerson& Who) const;
	ASpaceNpc* NearbyContact(int32 Id) const;
	TSharedPtr<struct FSpacePersonalCall> PersonalCall;
	void MarketPage(FSpaceMenuPage& Page, int32 Place);
	void JobsPage(FSpaceMenuPage& Page, int32 Place);
	void YardPage(FSpaceMenuPage& Page, int32 Place);
	void BayPage(FSpaceMenuPage& Page, int32 Place, int32 Bay);
	void StoresPage(FSpaceMenuPage& Page, int32 Place);
	void ShipsPage(FSpaceMenuPage& Page, int32 Place);
	void StandingPage(FSpaceMenuPage& Page);
	/** The world: its realms, places, lords held for ransom and the traffic on the lanes (SpaceWorldPanels.cpp). */
	void WorldPage(FSpaceMenuPage& Page);
	void RealmPage(FSpaceMenuPage& Page, ESpaceFaction Which);
	/** One of the player's own places: its tax, its garrison and its works. */
	void HoldingPage(FSpaceMenuPage& Page, int32 Place);
	/** A place: how its people feel, its underground as far as the player can know it, and what can be done there in the dark. */
	void PlacePage(FSpaceMenuPage& Page, int32 Place);
	/** A movement: its cause, its leader, its cells and its war, and the player's part in it. */
	void MovementPage(FSpaceMenuPage& Page, int32 MovementId);
	/** The player's company: its money, what it owns and what it is building; and where to build next. */
	void CompanyPage(FSpaceMenuPage& Page);
	void CompanyBuildPage(FSpaceMenuPage& Page);
	void CompanyWorksPage(FSpaceMenuPage& Page, int32 Place);
	void CompanyOutpostPage(FSpaceMenuPage& Page);
	/** An audience with a lord: what they want, gifts, asking what they know, land, winning them over. */
	void LordPage(FSpaceMenuPage& Page, int32 LordId);
	void FeastPage(FSpaceMenuPage& Page, int32 Place);
	/** One of the player's freighter fleets: where it may and may not trade, and selling it. */
	void FreighterPage(FSpaceMenuPage& Page, int32 FleetId);
	/** The player's host: where to send it, or standing it down. */
	void HostPage(FSpaceMenuPage& Page);

	// --- going between the stars (SpaceGalaxyTravel.cpp) ---
public:
	/** Whether the player is in Helion (the system with its own art), or in one of the galaxy's greybox stand-ins. */
	bool IsHomeSystem() const;
	int32 StarHere() const { return HereStar >= 0 ? HereStar : Sim.HomeStar(); }
	int32 RouteTarget() const { return RouteStar; }
	/** The star the player means to go to: the next gate along the way becomes the ship's destination. */
	void SetRoute(int32 Star);
	/** Into another star's system now (as by the lane from FromStar): the lane jump, and checks. */
	void EnterStar(int32 Star, int32 FromStar);
	/** The places of the system the player is in, as greybox stand-ins. */
	const TArray<TObjectPtr<class ASpaceGreybox>>& StandIns() const { return Greyboxes; }
private:
	void ShowHelion(bool bShow);
	void ClearElsewhere();
	void AddGates(int32 Star);
	void BuildElsewhere(int32 Star);
	void KeepHelion();
	int32 NextStarTo(int32 Goal) const;
	void UpdateChart();
	void TickGalaxy(float DeltaSeconds);
	int32 HereStar = -1;
	int32 RouteStar = -1;
	int32 SavedStar = -1;     // the star the game was kept in (to go back to once the world is up)
	int32 SavedStarPlace = -1; // and the port in it
	FSpaceSystem HelionSystem;
	bool bHelionKept = false;
	double ChartClock = 0.0;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceGreybox>> Greyboxes;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceSite>> ElsewhereSites;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceSite>> HelionExtraSites;

	/** Data-driven Arden planetary sites loaded from Content/Places/arden_world_manifest.json and streamed by distance. */
	struct FArdenStreamedSite
	{
		FString AssetId;
		FString Title;
		FString BiomeTarget;
		int32 PlaceIndex = -1;
		planet::Vec3d GroundDir{1.0, 0.0, 0.0};
		double HeightM = 0.0;
		double FlatRadiusM = 100.0;
		double BlendRadiusM = 120.0;
		uint32 PeopleSeed = 2001u;
		double StreamSpawnCm = 1400000.0;   // 14 km
		double StreamDespawnCm = 1800000.0; // 18 km
		bool bPadsRegistered = false;
		TWeakObjectPtr<class ASpaceSite> Actor;
	};
	TArray<FArdenStreamedSite> ArdenManifestSites;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceSite>> ArdenStreamedActors;
	double ArdenStreamClock = 0.0;
	bool bArdenPlacesPopulated = false;
	void LoadArdenWorldManifest();
	void StreamArdenSites(const FVector& PlayerPosCm);
	/** Distance-culls distant planetary & orbital sites (25 km / 60 km hysteresis) so off-world megacities don't waste GPU/CPU. */
	void UpdateSiteVisibility(const FVector& ViewerCm, bool bForceAll = false);
	double SiteVisibilityClock = 0.0;
	UPROPERTY()
	TArray<TObjectPtr<ASpaceRocks>> GreyRocks;
	int32 CompanyNamePick = 0;
	FString FleetDoing(const struct FSpaceFleet& Each) const;
	void FactionPage(FSpaceMenuPage& Page, ESpaceFaction Which, int32 Place);
	void PackPage(FSpaceMenuPage& Page);
	void HoldPage(FSpaceMenuPage& Page);
	void SystemsPage(FSpaceMenuPage& Page);
	void TakenPage(FSpaceMenuPage& Page);
	/** The lines for the factions' work: what one faction offers (and what is in hand for it), or all that is in hand (None). */
	void WorkRows(FSpaceMenuPage& Page, ESpaceFaction Which);
	void CommissionPage(FSpaceMenuPage& Page, int32 Id);
	void CrewPage(FSpaceMenuPage& Page, int32 Place);
	void AboardPage(FSpaceMenuPage& Page);
	void LedgerPage(FSpaceMenuPage& Page);
	/** Two inventories side by side, things passed between them: yours on the left. bTrade: for money, at their prices. */
	void TransferPage(FSpaceMenuPage& Page, FSpaceInventory* Yours, FSpaceInventory* Theirs, const FString& Title, const FString& Subtitle, int32 PersonId, bool bTrade);
	void TalkPage(FSpaceMenuPage& Page, int32 PersonId);
	void SetUpFactions();
	int32 ServiceTab = 0;
	int32 BooksTab = 0;
	void SetUpBooks();
	void TickBooks(float DeltaSeconds);
	/** Raiders for bounties taken and for ambushes, ore into the hold, kills paid, and what happens when the ship is lost. */
	void TickFight(float DeltaSeconds);
	void SaveGame();
	/** For the check of loading: writes a kept game, landed at the station with known money, fuel and cargo. */
	void WriteTestSave();
	bool bLoadTest = false;
	int32 LoadTestPlace = -1;  // (-LoadElsewhere: the port in another system the check's game is kept at)
	int32 LoadTestStar = -1;
	bool LoadGame();
	/** Starts the player at a built place: the ship on its first pad, the player on foot behind the ramp or in the pilot's seat. */
	ASpaceSite* RequestedPort() const;
	bool StartAt(ASpaceSite* Site, bool bOnFoot);
	ASpaceSite* SiteOf(int32 Place) const;
public:
	/** The built place whose walks pass within Reach of a point, if there is one. */
	ASpaceSite* SiteNear(const FVector& WorldCm, double ReachCm = 2500.0) const;
	/** A built place whose physicalized elevator can be summoned or ridden from WorldCm. */
	ASpaceSite* FindElevatorSiteNear(const FVector& WorldCm) const;
private:
	void TickTradeTest(float DeltaSeconds);
	/** The check of items, machinery, factions and people, and pictures of every panel (SpaceSystemsTest.cpp). */
	void TickSystemsTest(float DeltaSeconds);
	bool bSystemsTest = false;
	void TickFightTest(float DeltaSeconds);

	/** What the skills were last seen to learn from (counters that only grow), and the learning done each frame. */
	int64 SeenTraded = 0;
	int32 SeenHits = 0;
	int32 SeenLanded = 0;
	int32 SeenCrew = 0;
	void TickSkills(float DeltaSeconds);
	void Learn(ESpaceSkill Which, double Amount);
	/** The world's fleets that are near enough to be seen, as the ships put up for them. */
	TMap<int32, TArray<TWeakObjectPtr<class ASpaceRaider>>> FleetCraft;
	double FleetClock = 0.0;
	/** Escorts taken: each convoy, once its escort is near, flies out of port to its cruise point with raiders after it. */
	struct FEscortRun
	{
		bool bStarted = false;
		TArray<TWeakObjectPtr<class ASpaceRaider>> Convoy;
		FVector BoundCm = FVector::ZeroVector;
		double ThereCm = 1000000.0; // how near the cruise point counts as there
		double AwayFor = 0.0;
		int32 Star = -1;           // the system it is flown in
	};
	TMap<int32, FEscortRun> Escorts;
	/** Sieges near the player in the system they are in: the garrison's ships put up over the place (SpaceSieges.cpp),
	 *  against the besiegers' (put up by TickFleets), so that a siege can be fought in, on either side. */
	void TickSieges(float DeltaSeconds);
	TMap<int32, TArray<TWeakObjectPtr<class ASpaceRaider>>> GarrisonCraft;
	double SiegeClock = 0.0;
	TMap<int32, double> GarrisonCalm; // when the next flight of a garrison comes up, its last shot down
	TSharedPtr<class FSpaceFleetBattle> FleetWar;
	TSet<int32> SiegesSeen;           // sieges the player has been told of
	int32 HostOrder = 0;              // what the player's host has been told to do in a fight (ASpaceRaider::EOrder)
	/** Orders to the player's host when it is out with her (O): engage, form on her, hold; given to its ships as they come. */
	void TickHostOrders();
	static int32 GarrisonFleet(const int32 Place) { return -(1000 + Place); }
	/** The siege check (SpaceSiegeTest.cpp): the player's host lays siege to Fallow; over it, the garrison is put up and
	 *  shot down, and the place falls to the player's realm. */
	void TickSiegeTest(float DeltaSeconds);
	bool bSiegeTest = false;
public:
	// --- fleet battles (SpaceFleetGame.cpp; the battle itself in SpaceFleet.h) ---
	/** The fleet battle going on where the player is, if any. */
	const class FSpaceFleetBattle* FleetBattle() const { return FleetWar.Get(); }
	class FSpaceFleetBattle* FleetBattle() { return FleetWar.Get(); }
	/** Sets out a fleet battle with the player in it (at a post, in a group); the battle's sides are filled by the caller. */
	class FSpaceFleetBattle& StartFleetBattle(const FVector& CentreCm, const FVector& Up);
	void TickFleetBattle(float DeltaSeconds);
	/** The command view's overlay (drawn by the HUD over the 3D view): markers on every ship of the player's side and
	 *  every enemy one their fleet sees, the battle's plane, orders, and the order of battle. Place: world to screen. */
	void DrawFleetMap(const struct FSpacePaint& Paint, float W, float H, TFunctionRef<bool(const FVector&, FVector2D&)> Place) const;
	/** The command view: a camera over the battle, moved about it (W A S D, Q E round, the wheel in and out, Z X tilt). */
	struct FCommandView
	{
		FVector Focus = FVector::ZeroVector;
		FVector Ahead0 = FVector::ForwardVector;
		FVector Right0 = FVector::RightVector;
		double Yaw = 0.0;
		double Pitch = 0.9;
		double Distance = 4.0e6;
		bool bOpen = false;
		bool bSlow = false;
		FVector CameraAt() const;
	};
	FCommandView CommandView;
	UPROPERTY()
	TObjectPtr<class ACameraActor> CommandCamera;
	void TickCommandView(float DeltaSeconds);
	/** Whether the player's fleet sees a point (an enemy ship there): within 35 km of one of its warships, 15 km of a fighter or of the player's ship. */
	bool FleetSees(const FVector& At, int32 Side) const;
	int32 FleetSelected = -1;   // the group picked on the map
	void FleetOrderKeys();
	// --- fleet battles from the world (SpaceFleetWorld.cpp) ---
	/** Where the game has one of the world's fleets: high over the place it is at, or on its lane. */
	FVector FleetWorldCm(const struct FSpaceFleet& Fleet) const;
	void TickWorldBattles(float DeltaSeconds);
	void StartWorldBattle(const TArray<int32>& Ours, const TArray<int32>& Theirs, int32 Besieged);
	/** What a battle from the world has cost the world, as it goes; and when it is over, the fleets given back. */
	void SettleWorldBattle();
	double WorldBattleClock = 0.0;
	double WorldBattleCalm = 0.0;
	TArray<int32> WorldBattleFleets;
	int32 WorldBattlePlace = -1;
	bool WorldBattleSettled = true;
	TMap<int32, double> WorldBattleOwed;
	/** A world fleet set out into the battle (at once, or arriving by jump), as a group (and its fighters). */
	int32 SetOutFleet(int32 Side, const struct FSpaceFleet& Fleet, const FVector& Spot, const FVector& Facing, bool bByJump);
	int32 BattleSideOf(ESpaceFaction Of) const;
	/** Those of either side elsewhere in the system called to the battle, to come by jump in a minute or two (at most
	 *  MostEach a side; Readiness scales how likely each is to come: a small fight draws fewer). */
	void CallReinforcements(bool bSure = false, int32 MostEach = 2, double Readiness = 1.0);
	void TickReinforcements();
	struct FWorldInbound
	{
		int32 Fleet = -1;
		int32 Side = 0;
		double At = 0.0;
	};
	TArray<FWorldInbound> WorldInbound;
	/** The fleet battle check (SpaceFleetTest.cpp), and the one of a battle from the world (SpaceFleetWorldTest.cpp). */
	void TickFleetTest(float DeltaSeconds);
	bool bFleetTest = false;
	void TickFleetWorldTest(float DeltaSeconds);
	bool bFleetWorldTest = false;
	// --- every fight an engagement (SpaceSkirmish.cpp) ---
	/** A fight starting where the player is (raiders on her, a bounty's wing, an ambush on a convoy she escorts, a patrol
	 *  of her side's at odds with someone): set out as an engagement from the craft already flying, which grows as others
	 *  come. While one is on, whoever comes near later joins it. */
	void TickSkirmishes(float DeltaSeconds);
	void StartSkirmish();
	void TickJoiners();
	/**
	 * A fight near the player that she has no part in (two others at it: a patrol and raiders, raiders on a convoy that
	 * is not hers): an engagement all the same, which she watches until she takes a side, by firing on the other.
	 */
	bool FindNearbyFight(class ASpaceRaider*& OutA, class ASpaceRaider*& OutB) const;
	void StartObservedFight(class ASpaceRaider* A, class ASpaceRaider* B);
	/** Which side of an engagement a craft is on by its colours (its own faction's, or with whoever its realm is at war with the other's); -1 for neither. */
	int32 SideOfCraft(const class ASpaceRaider* Craft) const;
	/** The player joins a side of a fight she was only watching: her ship a group of its own on it, at a post by her rank and ship. */
	void TakeSide(int32 Side);
	double ObservedNoticeClock = 0.0;
	/** A craft into the engagement on a side: into the group of its own kind there (its world fleet, its bounty, its
	 *  colours), or a new one. */
	void AdoptCraft(int32 Side, class ASpaceRaider* Craft, int32 TargetGroup, bool bJoining = false);
	/** A hostile craft in a fight with the player's side: after her, her fighters, a convoy she escorts, a ship of her side. */
	bool InTheFight(const class ASpaceRaider* Craft) const;
	bool IsConvoyCraft(const class ASpaceRaider* Craft) const;
	/** The engagement over and done with: its own craft cleared away, those taken in let go (the beaten running). */
	void EndEngagement();
	double SkirmishClock = 0.0;
	double EngagementOverAt = 0.0;
	bool bNoSkirmish = false;
	// --- hailing other ships (SpaceHail.cpp) ---
	/** X from the pilot's seat, out of a fight she has a side in: hails the ship she has locked (its news; a hauler can be
	 *  told to put its cargo out to her). */
	void TickHail();
	void OpenHail(class ASpaceRaider* Who);
	enum class EHailDemand : uint8 { Paid, Refused, TooSoon, NoOne };
	/**
	 * Her demand that a hauler put its cargo out the lock to her: piracy, and its people take it badly whether it pays
	 * or not. Whether its captain does is by the odds as he sees them (her ship and wing against it and its own near it).
	 * OutTonnes: what came aboard.
	 */
	EHailDemand DemandCargo(class ASpaceRaider* Hauler, int32& OutTonnes);
	double CargoDemandChance(const class ASpaceRaider* Hauler) const;
	/** Lines of what has been happening, as a ship's people would tell it. */
	TArray<FString> NewsToTell(int32 Count) const;
	TMap<TWeakObjectPtr<class ASpaceRaider>, double> HailedAt;
	/** Haulers set on by raiders near her call for help; if she takes their part and they come through it, they pay her
	 *  for it and their people think the better of her (settled when the fight is over). */
	void SettleMayday();
	int32 MaydaySide = -1;
	ESpaceFaction MaydayFaction = ESpaceFaction::None;
	TArray<TWeakObjectPtr<class ASpaceRaider>> MaydayCraft;
	int32 MaydaysAnswered = 0;
	// --- patrols stopping her (SpaceInspection.cpp) ---
	/** A lawful power's patrol coming near her out in the lanes may stop her to search her hold (the likelier the more they
	 *  suspect her, or running dark): it holds off on her quarter and hails her. */
	void TickInspection(float DeltaSeconds);
	enum class EInspectionAnswer : uint8 { Submit, Bribe, Refuse };
	/** Her answer: let them search (arms they mind taken, a fine), offer them something to look the other way (they may
	 *  take it, or take offence and search all the same), or refuse (they open fire). */
	void AnswerInspection(EInspectionAnswer Answer);
	int32 InspectionBribe() const;
	double BribeTaken() const;
	struct FInspection
	{
		bool bOpen = false;
		ESpaceFaction By = ESpaceFaction::None;
		TArray<TWeakObjectPtr<class ASpaceRaider>> Patrol;
		double Clock = 0.0;
		bool bMenuSeen = false;
		FString Result;   // what came of the last one, in a few words
	};
	FInspection Inspection;
	TSet<TWeakObjectPtr<class ASpaceRaider>> Inspected;  // patrol craft that have looked her over already
	double InspectClock = 0.0;
	bool bInspections = true;          // (off in the checks, unless one is about it)
	double InspectionOdds = -1.0;      // (a check sets it to make a stop sure)
	// --- hunted (SpaceHunters.cpp) ---
	/** Wanted by a power, she is now and then hunted out in the lanes by its marshals: they come up on her quarter and hail
	 *  her to come quietly (a fine, and her name cleared) or be taken the hard way. */
	void TickHunters(float DeltaSeconds);
	bool SendHunters(ESpaceFaction By);
	enum class EHuntedAnswer : uint8 { PayFine, Refuse };
	void AnswerHunters(EHuntedAnswer Answer);
	int32 FineOwed(ESpaceFaction By) const;
	struct FHunt
	{
		bool bOn = false;
		bool bHailed = false;
		ESpaceFaction By = ESpaceFaction::None;
		TArray<TWeakObjectPtr<class ASpaceRaider>> Marshals;
		double Clock = 0.0;
		bool bMenuSeen = false;
		FString Result;
	};
	FHunt Hunt;
	double HuntClock = 600.0;
	bool bHunters = true;            // (off in the checks, unless one is about it)
	// --- raiders' demands (SpaceShakedown.cpp) ---
	/**
	 * Raiders come up on a ship with goods in her hold: rather than fight for them, they hold off on her quarter and hail
	 * her (a share of her goods out of the lock, or a fight); if she is plainly too strong for them they sheer off
	 * instead. True if they did either (no fight, yet).
	 */
	bool OfferShakedown(const TArray<class ASpaceRaider*>& Them);
	void TickShakedown(float DeltaSeconds);
	/** Her answer: put the goods out (they take them and go), refuse (they come on), or warn them off (they may believe her). */
	enum class EShakedownAnswer : uint8 { Pay, Refuse, WarnOff };
	void AnswerShakedown(EShakedownAnswer Answer);
	/** How likely raiders are to believe her if she warns them off (her ship and wing against them; her standing). */
	double WarnOffChance() const;
	/** Her strength against theirs as raiders reckon it (2: twice theirs). */
	double OddsAgainstRaiders(const TArray<class ASpaceRaider*>& Them) const;
	struct FShakedown
	{
		bool bOpen = false;
		TArray<TWeakObjectPtr<class ASpaceRaider>> Raiders;
		TArray<double> Health;               // each one's shield and hull when it began: hit since, the answer is given
		TArray<TPair<int32, int32>> Goods;   // what they want: item type, tonnes
		int32 Tonnes = 0;
		double Clock = 0.0;
		bool bMenuSeen = false;
	};
	FShakedown Shakedown;
	/** Raiders who have her beaten in a fight (her shields gone, her hull low) offer terms, once a fight: the whole of her
	 *  goods out the lock and she can limp home. Taken, their side breaks off; refused (or not answered), it goes on. */
	void OfferTerms();
	bool bTermsOffered = false;
	bool bTermsOpen = false;
	double TermsClock = 0.0;
	void AnswerTerms(bool bTake);
	TSet<TWeakObjectPtr<class ASpaceRaider>> ShakenDown;  // asked once already: they do not ask twice
	bool bShakedowns = true;              // (off in the checks, unless one is about it)
	int32 ShakedownsPaid = 0;
	/** The check of a small fight become an engagement (SpaceSkirmishTest.cpp). */
	void TickSkirmishTest(float DeltaSeconds);
	bool bSkirmishTest = false;
	/** The ship's company against boarders (SpaceBoardersTest.cpp). */
	void TickBoardersTest(float DeltaSeconds);
	bool bBoardersTest = false;

private:
	/** The stand-in port check (SpacePortTest.cpp): up its ramp on foot, and a pirate raid on it beaten off. */
	void TickPortTest(float DeltaSeconds);
	bool bPortTest = false;
	/** Where a place of the world is on this system's map, or -1 if it is not in the system the player is in. */
	int32 LocalIndexOf(int32 WorldPlace) const;
	/** Where a port's traffic comes and goes: over it, for a place on the ground, and which way is out from it. */
	planet::Vec3d PortSkyM(int32 Index, planet::Vec3d& OutUp) const;
	void TickEscorts(float DeltaSeconds);
	TMap<int32, double> FleetCalled; // fleet to when it was last called out on the scope
	void TickFleets(float DeltaSeconds);
	FSpaceInventory PlayerPack;
	TSharedPtr<FJsonObject> SavedMachinery;
	TArray<FKeptShip> LaidUp;
	/** Lays up the ship being flown at a port, as she is. */
	FKeptShip LayUp(int32 Place) const;
	/** Makes the ship being flown into one that was laid up. */
	void TakeOut(const FKeptShip& Kept);
	TMap<int32, double> Alarms; // place to the time the alarm there dies down

	void TickBoarding(float DeltaSeconds);
	/** The ship's company's mind in a fight aboard: who holds where, who shelters, who tends whom; and the callouts. */
	void TickCompany(float DeltaSeconds);
	/** The boarding party's mind: their leader, what they came for, stacking at doors, breaking, giving up. */
	void TickParty(float DeltaSeconds);
	void ShipsCompanyPage(struct FSpaceMenuPage& Page);
	/** What can be done with the prisoners in the brig at a port: handed over for a bounty, ransomed, let go. */
	void PrisonerRows(struct FSpaceMenuPage& Page, int32 Place);
	/** Says something over the ship's speakers, by one of the crew: heard wherever the captain is aboard (or at the helm). */
	void CrewCalls(const FString& Who, const FString& Words, double Gap = 2.5);
	struct FBoardingPartyState
	{
		enum class EAim : uint8 { Seize, Loot, Wreck };
		EAim Aim = EAim::Loot;
		int32 Goal = -1;          // the compartment they make for
		int32 Started = 0;        // how many came aboard
		double WorkFor = 0.0;     // seconds at what they came for
		double WorkClock = 0.0;
		double HeldBridgeFor = 0.0;
		int32 Tonnes = 0;         // taken from the hold so far (back if they are beaten, gone if they get away)
		int32 CargoAtStart = 0;   // what was in the hold when they came aboard
		TArray<int32> TakenGoods; // which goods, a tonne each
		int32 Wrecked = 0;
		int32 GotAway = 0;
		int32 Taken = 0;
		bool bBroken = false;
		bool bOver = false;
		bool bHaveBridge = false;
		int32 CalledRoom = -2;    // where the crew last called them as being
		double MoraleClock = 0.0;
		TWeakObjectPtr<class ASpaceNpc> Leader;
	} Party;
	FBoardingPartyState LastParty; // how the last boarding went, once it is done with
	ECompanyOrder CompanyOrders = ECompanyOrder::OwnJudgement;
	double CompanyClock = 0.0;
	double CallClock = 0.0;
	double PartyClock = 0.0;
	bool bActionStations = false;
	bool bAlertSounded = false;   // action stations by the captain's word, with nobody aboard yet
	double BraceRest = 0.0;       // before the crew can be braced again
	/** The player's own boarding party, away aboard another ship: who, where, and whose she was. */
	void TickAwayParty();
	/**
	 * Fires and breaches aboard the player's ship, compartment by compartment (SpaceAboard.cpp): what gets through her
	 * shields may set a compartment burning, or open it to space. Fires grow, spread through the doorways, wreck the
	 * machinery and hurt whoever is in them, until the crew put them out; a breach vents the compartment until it is
	 * patched (with a hull patch, or slowly without).
	 */
public:
	void HullHit(const FVector& AtCm, double Through);
	double FireIn(int32 Room) const { return Fires.IsValidIndex(Room) ? Fires[Room] : 0.0; }
	bool IsBreached(int32 Room) const { return Breaches.IsValidIndex(Room) && Breaches[Room] > 0.0; }
	/** Starts a fire (or a breach) in a compartment of her, as a hit would (for checks, and for what else sets ships alight). */
	void SetAlight(int32 Room, double Fire);
	void Breach(int32 Room, const FVector& AtM);
private:
	void TickFires(float DeltaSeconds);
	TArray<double> Fires;          // per compartment of her: 0 none .. 1 an inferno
	TArray<double> Breaches;       // per compartment: >0 open to space (the seconds of patching it still wants)
	TArray<FVector> BreachPoints;  // where in each the hole is
	FString FiresShip;
	double FireClock = 0.0;
	/**
	 * A siege engagement over a place on a world's surface (SpaceGroundAssault.cpp): the besiegers put troops down
	 * once they have the better of it in the air, the place's watch turns out against them on foot, and each
	 * side's fighters over the place strafe the other's people on the ground; the troops taking it break its garrison.
	 */
	void TickGroundAssault(float DeltaSeconds);
	int32 AssaultPlace = -1;          // where troops are down (-1: none)
	ESpaceFaction AssaultBy = ESpaceFaction::None;
	int32 AssaultSide = -1;
	double AssaultClock = 0.0;
	double StrafeClock = 0.0;
	bool bAssaultTried = false;       // once an engagement
	bool bTroopsOrdered = false;      // the player, commanding the besiegers, has ordered the troops down (F10)
	double ReinforceClock = 0.0;      // before more of the garrison turns out on foot
	TWeakObjectPtr<class ASpaceRaider> AssaultLander; // the dropship bringing the troops down
	int32 TroopsAboard = 0;           // still aboard it, to come out when it lands
	int32 Reinforced = 0;
	int32 AssaultWaves = 0;           // dropships sent down (a second wave if the first is faring badly and the air allows)
	bool bSecondWaveOrdered = false;  // the player's F10 again, the first wave down
	/** The captain leading her boarding party on foot through the prize (SpaceBoardingAction.cpp). */
	bool StartBoardingAction(class ASpaceWarship* Prize, int32 Side, const TArray<class ASpaceNpc*>& Going);
	void TickBoardingAction(float DeltaSeconds);
	void EndBoardingAction(bool bTaken);
	struct FBoardingActionState
	{
		bool bOn = false;
		TWeakObjectPtr<class ASpaceWarship> Prize;
		TArray<TWeakObjectPtr<class ASpaceNpc>> Party;
		TArray<TWeakObjectPtr<class ASpaceNpc>> Defenders;
		TArray<FString> PartyNames;
		int32 Side = -1;
		ESpaceFaction Ours = ESpaceFaction::None;
		ESpaceFaction Theirs = ESpaceFaction::None;
		FString PrizeName;
		double Clock = 0.0;
		double BridgeHeldFor = 0.0;
		double ThinkClock = 0.0;
		int32 DefendersStart = 0;
		int32 CalledRoom = -2;
		FVector ReturnM = FVector::ZeroVector; // where she was aboard her own ship, to come back to
	} Action;
	UPROPERTY()
	TObjectPtr<ASpaceShip> BoardingShell;
	/** The helmsman flying her: their commands, by the captain's order. */
	void TickHelm(float DeltaSeconds);
	TWeakObjectPtr<class ASpaceNpc> Helmsman;
	double HelmClock = 0.0;
	TArray<FString> AwayParty;
	TWeakObjectPtr<class ASpaceWarship> AwayPrize;
	ESpaceFaction AwayFaction = ESpaceFaction::None;
	FString AwayPrizeName;
	FString BoardersAimGiven;
	TSet<FString> CrewDownCalled;
	/** Rounds of her machinery on a quiet watch (SpaceCrewRoutine.h). */
	TSharedPtr<struct FSpaceCrewWatch> CrewWatch;
	/**
	 * Prize money: what the crew expect a share of after a fight won or a prize taken (cr), and since when (the game's
	 * clock). Shared out (Y), their spirits rise; left owing past a day, they sour, a little each day.
	 */
	void OwePrizeMoney(int32 Credits, const FString& For);
	void TickPrizeMoney(float DeltaSeconds);
	int32 PrizeOwed = 0;
	double PrizeOwedSince = 0.0;
	double PrizeSourClock = 0.0;
	FString PrizeFor;
	/** A prisoner in the brig: questioned (once each), offered a berth (SpaceAboard.cpp). */
	void BrigPage(struct FSpaceMenuPage& Page, int32 PersonId);
	TSet<int32> Questioned;
	/** Talk at the mess, off watch: a word and an answer now and then, heard by the captain if she is near. */
	void TickMessTalk(float DeltaSeconds);
	double MessTalkClock = 20.0;
	TArray<TPair<double, TPair<FString, FString>>> MessLines; // said by whom, when
	int32 MessTopic = 0;
	/** Those who would not carry out the last dangerous order (low in spirits): they hold the bridge instead. */
	TSet<FString> Unwilling;
	TArray<TPair<double, TPair<FString, FString>>> Acks; // the crew answering an order: when, who, what
	void TickRaid(float DeltaSeconds);
	/** Other ships calling at whatever port the player is at or near: one at a time, on a pad that is free. */
	void TickTraffic(float DeltaSeconds);
	/** Has a ship call at a port now, on a pad the player is not using: false if there is none free (or one is calling already). */
	bool CallVisitorTo(class ASpaceSite* Port);
	/** Launches an ambient AI traffic ship flying a live approach/departure/patrol corridor over Port. */
	bool SpawnAmbientTrafficOver(class ASpaceSite* Port);
	UPROPERTY()
	TObjectPtr<class ASpaceVisitor> Visitor;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceVisitor>> AmbientTraffic;
	double TrafficClock = 35.0;
	double AmbientTrafficClock = 4.0;
	int32 AmbientTrafficSeq = 0;
	bool bVisitorDown = false;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceNpc>> RaidFolk;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceNpc>> RaidWatch;
	int32 RaidPlace = -1;
	ESpaceFaction RaidClan = ESpaceFaction::Kites;
	/** A place raided on foot: where, which way up, its way in, where its watch stands to. */
	struct FRaidAt
	{
		int32 Place = -1;
		FVector Middle = FVector::ZeroVector;
		FVector Up = FVector::UpVector;
		FVector Gate = FVector::ZeroVector;
		FVector Ahead = FVector::ForwardVector;
		TArray<FVector> Spots;
		int32 OnWatch = 0;
		class ASpaceSite* Site = nullptr;
		class APlanetActor* Body = nullptr; // the body it stands on (Helion's home world if none)
	};
	int32 StartRaid(const FRaidAt& Where, int32 Count, ESpaceFaction Clan);
	/**
	 * A raiding party's nerve (troops off a dropship's too): its losses (half of it gone), its leader down, and being
	 * outnumbered by the watch break it. Broken, the badly hurt give themselves up to the watch and the rest run back
	 * the way they came; the raid is beaten off.
	 */
	void TickRaidNerve(float DeltaSeconds);
	bool bRaidBroken = false;
	int32 RaidTaken = 0;          // raiders who gave themselves up
	int32 RaidNerveFrom = 0;
	/** The watch's nerve, the same way: cut down and badly outnumbered, it breaks and runs for cover (the raiders then
	 *  take what they came for and go; troops off a dropship have the place). */
	bool bWatchBroken = false;      // the party whose nerve it is: from this one of RaidFolk (a second wave after a broken first is fresh)
	double RaidNerveClock = 0.0;
	/** More of them put down beyond the way in to a raid already on (a second wave); how many. */
	int32 ReinforceRaid(const FRaidAt& Where, int32 Count, ESpaceFaction Clan);
	void PutRaidersDown(const FRaidAt& Where, int32 Count, ESpaceFaction Clan, int32 First);
	int32 RaidRound = 0;
	int32 RaidKills = 0;
	double RaidFor = 0.0;
	double RaidClock = 500.0;
	/** A look at the people of a place: their day, a raid on them, and the crew on foot (SpacePeopleTest.cpp). */
	void TickPeopleTest(float DeltaSeconds);
	bool bPeopleTest = false;
	/** The carrier bought, her fighters stowed, sent out and called home (SpaceCarrierTest.cpp). */
	void TickCarrierTest(float DeltaSeconds);
	bool bCarrierTest = false;
	/** The moon landed on and walked on (SpaceMoonTest.cpp). */
	void TickMoonTest(float DeltaSeconds);
	bool bMoonTest = false;
	/** The Citadel: aboard her in flight, her lifts ridden deck to deck, her hangar's doors worked (SpaceCitadelTest.cpp). */
	void TickCitadelTest(float DeltaSeconds);
	bool bCitadelTest = false;
	/** A place laid out from building blocks, stood where the outpost is: walked on, peopled, photographed (SpaceKitTest.cpp). */
	void TickKitTest(float DeltaSeconds);
	bool bKitTest = false;
	/** Live full-alive Arden biome location showcase (SpaceKitTest.cpp, driven by -PlanetArdenShowcase). */
	void TickArdenShowcase(float DeltaSeconds);
	bool bArdenShowcase = false;
	bool bArdenShowcaseCameraActive = false;
	/** Live UE 5.8 Vulkan SM6 showcase of all 6 V6 Star-Citizen Polaris ships (SpaceKitTest.cpp, driven by -PlanetV6FleetShowcase). */
	void TickV6FleetShowcase(float DeltaSeconds);
	bool bV6FleetShowcase = false;
	bool bV6FleetShowcaseCameraActive = false;
	/** Live in-game UE 5.8 MetaHuman cast showcase on Arden starport concourse (SpaceKitTest.cpp, driven by -PlanetMetaHumanShowcase). */
	void TickMetaHumanShowcase(float DeltaSeconds);
	bool bMetaHumanShowcase = false;
	bool bMetaHumanShowcaseCameraActive = false;

	// Automated 8-view playtest, FPS profiler & VSM verification harness (-PlaytestVerify, SpacePlaytestVerify.cpp).
	void TickPlaytestVerify(float DeltaSeconds);
	bool bPlaytestVerify = false;
	bool bPlaytestVerifyCameraActive = false;
	int32 PlaytestVerifyStage = 0;
	int32 PlaytestVerifySubStage = 0;
	double PlaytestVerifyClock = 0.0;
	int32 PlaytestVerifySampleFrames = 0;
	double PlaytestVerifySampleSec = 0.0;
	double PlaytestVerifySampleGameMs = 0.0;
	double PlaytestVerifySampleRenderMs = 0.0;
	double PlaytestVerifySampleGpuMs = 0.0;
	double PlaytestVerifySampleDraws = 0.0;
	double PlaytestVerifySampleTris = 0.0;
	bool bPlaytestVerifyProfiledStage = false;

	// Comprehensive 6-suite 34-scenario AutoQA screenshot + telemetry harness (-AutoQA, SpaceAutoQA.cpp).
	void InitAutoQAObserver();
	void ShutdownAutoQAObserver();
	void TickAutoQA(float DeltaSeconds);
	bool bAutoQA = false;
	bool bAutoQACameraActive = false;
	/** The look of the game: a small action close about a free camera, and pictures of it (SpaceLookTest.cpp). */
	void TickLookTest(float DeltaSeconds);
	bool bLookTest = false;
	/** Multi-biome landscape vista showcase across 6 landmark views (SpaceVistaTest.cpp). */
	void TickVistaTest(float DeltaSeconds);
	bool bVistaTest = false;
	bool bVistaCameraActive = false;
	/** A wingman given a ship, up after the player, and fighting (SpaceWingTest.cpp). */
	void TickWingTest(float DeltaSeconds);
	bool bWingTest = false;
	/** An escort of a real convoy out of port, raiders on the way (SpaceEscortTest.cpp). */
	void TickEscortTest(float DeltaSeconds);
	/** The ship's gear and ramp: pictures of each, and the rules for working them (SpaceGearTest.cpp). */
	void TickGearTest(float DeltaSeconds);
	bool bGearTest = false;
	/** Between the stars: route, gate, lane, a greybox station, its market, and home (SpaceGalaxyTest.cpp). */
	void TickGalaxyTest(float DeltaSeconds);
	bool bGalaxyTest = false;
	double BreachClock = -1.0; // boarders cutting through the shut ramp: how long they have been at it (-1: nobody is)
	double BreachLost = 0.0;
	double TestHigh = 0.0;
	int32 TestShots = 0;
	int32 PeopleSamples = 0;
	int32 PeopleOverlaps = 0;
	int32 PeopleWorst = 0;
	int32 PeopleInPlayer = 0;
	bool bEscortTest = false;
	/** A look round the Anchorage, with pictures (SpaceAnchorageTest.cpp). */
	void TickAnchorageTest(float DeltaSeconds);
	bool bAnchorageTest = false;
	/** The base on the moon: there, peopled, in port, walked in (SpaceTychoTest.cpp). */
	void TickTychoTest(float DeltaSeconds);
	bool bTychoTest = false;
	planet::Vec3d MoonSpot{1.0, 0.0, 0.0};
	TArray<FVector> PeopleWere;

	// A carrier's flight deck: the fighters she carries, which of them are out, and the models of those standing in their bays.
	void TickFlightDeck(float DeltaSeconds);
	void TickWing(float DeltaSeconds);
	double WingClock = 0.0;
	int32 DeckFighters = 0;
	TArray<bool> BayOut;
	bool bRecalling = false;

	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> ParkedFighters;

	UPROPERTY()
	TArray<TObjectPtr<class ASpaceNpc>> Boarders;

	FString CrewShip;
	int32 BoardingRound = 0;
	double BoardingClock = 0.0;
	double BoardingCooldown = 60.0;
	double AlongsideFor = 0.0;
	double UndefendedFor = 0.0;
	int32 StipendDay = 1;
	FSpaceMenu MenuStack;
	// A conversation lives while the actual person and their local menu
	// are both present. The weak references do not keep streamed rooms alive.
	struct FDialogue
	{
		TWeakObjectPtr<ASpaceNpc> Speaker;
		TWeakObjectPtr<ASpaceNpc> OfferTarget;
		TWeakObjectPtr<class USkeletalMeshComponent> FaceRig;
		FString Line;
		bool bCrew = false;
		bool bService = false;
		bool bRestoreThirdPerson = false;
		bool bCrouchedForSeat = false;
		bool bOffer = false;
		bool bDirections = false;
		TSharedPtr<struct FSpaceNeighbourWalk> WalkOffer;
		bool bIntroduced = false;
		// Opening the menu needn't cut off the guide mid-sentence.
		TWeakObjectPtr<ASpaceNpc> Presenter;
		FString Greeting;
		bool bFriendlyGreeting = false;
		bool bStory = false;
		bool bSurveyHelp = false;
		bool bGuestLedger = false;
		bool bShowPrint = false;
		SpaceHandGame::FMatch Hands;
		int32 StreetTopic = INDEX_NONE;
		int32 StreetSide = INDEX_NONE;
		bool bChoosingSide = false;
		TWeakObjectPtr<ASpaceNpc> Neighbour;
		bool bOrder = false;
		FString About;
	};
	FDialogue Dialogue;
	TWeakObjectPtr<ASpaceNpc> LocalGuide;
	TWeakObjectPtr<ASpaceNpc> WalkingGuide;
	TWeakObjectPtr<ASpaceNpc> JustIntroduced;
	double IntroductionTime = 0.;
	friend struct FSpaceWalkTake;
	friend struct FSpaceDailyLife; // counts which way the places of all sites look (-PlaceFacing -EveryPlace)
	friend struct FSpaceFlightVisit;
	friend struct FSpaceReplyTake;
	friend struct FSpaceCourierTake;
	struct FGuidePath
	{
		TWeakObjectPtr<ASpaceNpc> Destination;
		FVector LastStart = FVector::ZeroVector;
		FVector LastGoal = FVector::ZeroVector;
		TArray<FVector> Steps;
		double Age = 0.;
		double RemainingM = 0.;
	};
	FGuidePath GuidePath;
	void UpdateLocalGuide(double Dt);
	double GuideSeconds = 0.0;
	double GuideRefresh = 0.0;
	float DialogueBlend = 0.f;
	FVector DialogueAimCm = FVector::ZeroVector;
	double DialogueHandFrame = 0.;
	void TickDialogue(float DeltaSeconds);
	void DialoguePage(FSpaceMenuPage& Page);
	bool CanPlayHands(const ASpaceNpc& Speaker) const;
	void OfferHands(FSpaceMenuPage& Page);
	void HandsPage(FSpaceMenuPage& Page);
	void HandsTick(float DeltaSeconds);
	void HandsAnswer(int32 Choice);
	int32 Reception(const ASpaceNpc& Speaker) const;
	void GuestChoice(FSpaceMenuPage& Page, ASpaceNpc& Speaker);
	void GuestLedger(FSpaceMenuPage& Page, const ASpaceSite* Site, int32 Desk, bool bTalking);
	FString GuestNotice;
	bool bGuestReceipt = false;
	void FinishIntroduction();
	void Respond(const FString& Line, bool bFriendly = false, bool bExplain = false);
	ASpaceNpc* FindContact(const ASpaceNpc* From, const FString& Role, bool bCheckRoute = false) const;
	uint64 MenuOpenedFrame = 0;
	bool bPaused = false;
	void PausePage(struct FSpaceMenuPage& Page);
	void KeysPage(struct FSpaceMenuPage& Page);
	void NewsPage(struct FSpaceMenuPage& Page, int32 PersonId);
	FVector2D LastMouse = FVector2D::ZeroVector;
	FString BannerText;
	double BannerUntil = 0.0;
	int32 LastDocked = -1;
	int32 SavedPlace = -1;
	double LastFuel = 1.0;
	double FuelOwed = 0.0;
	double SavedFuel = 1.0;
	double SavedHull = 1.0;
	bool bSavedRampShut = false;
	bool bSavedAutoGear = true;
	bool bScripted = false;   // a check is running: nothing is kept between runs
	static constexpr int32 FuelPrice = 600; // credits for a full tank

	UPROPERTY()
	TObjectPtr<ASpaceSite> Anchorage;

	/** Meridian, the capital: a port city on the home planet. */
	UPROPERTY()
	TObjectPtr<ASpaceSite> City;

	planet::Vec3d CityDir{1.0, 0.0, 0.0};

	/** Tycho Deep, the Concord's base on the moon; and where on the moon it stands. */
	UPROPERTY()
	TObjectPtr<ASpaceSite> Base;
	planet::Vec3d BaseDir{1.0, 0.0, 0.0};

	/** The Kiln, the Guild's lumenite claim on Cinder; and where on Cinder it stands. */
	UPROPERTY()
	TObjectPtr<ASpaceSite> Claim;
	planet::Vec3d ClaimDir{1.0, 0.0, 0.0};
	/** Level dry open ground for a city, some tens of kilometres from the site. */
	planet::Vec3d FindCityGround() const;

	UPROPERTY()
	TObjectPtr<ASpaceBattle> Battle;

	UPROPERTY()
	TObjectPtr<ASpaceRocks> ShoalRocks;

	UPROPERTY()
	TObjectPtr<ASpaceRocks> RingRocks;

	/** The raiders' camp: their ship on the ground and the raiders about it. */
	void SetUpCamp();
	void FillCamp();
	void PopulatePlaces();
	bool bCampBuilt = false;
	FSpaceShipExterior CampShip;
	void TickGroundTest(float DeltaSeconds);
	/** A look round Meridian, with pictures (SpaceCityTest.cpp). */
	void TickCityTest(float DeltaSeconds);
	bool bCityTest = false;

	UPROPERTY()
	TArray<TObjectPtr<class ASpaceNpc>> CampFolk;
	UPROPERTY()
	TArray<TObjectPtr<class ASpaceStore>> CampStores;

	TSet<TObjectPtr<class ASpaceNpc>> CampCounted; // raiders whose fall has been paid for
	planet::Vec3d CampDir{1.0, 0.0, 0.0};
	FVector CampHeading = FVector::ForwardVector;
	double CampEmptyFor = 0.0;
	int32 CampRound = 0; // how many times the camp has been filled: each lot are different people
	bool bGroundTest = false;
	double TestLow = 100.0;
	FVector TestAt = FVector::ZeroVector;
	int32 TestNumber = 0;

	/** The hired crew, as people standing at their stations aboard the ship: kept in step with the books. */
	UPROPERTY()
	TMap<FString, TObjectPtr<class ASpaceNpc>> CrewAboard;

	TSet<int32> BountyWings; // bounties whose raiders are already flying
	double AmbushClock = 150.0;

	// The trade and fight tests.
	bool bTradeTest = false;
	bool bFightTest = false;
	int32 TestPhase = 0;
	int32 TestPictures = 0;
	double TestClock = 0.0;
	double TestLogAt = 0.0;
	int32 TestFailures = 0;
	int32 TestNote = 0;
	int32 TestCredits = 0;

	/** The built places, where their content exists. */
	UPROPERTY()
	TObjectPtr<ASpaceSite> Outpost;

	UPROPERTY()
	TObjectPtr<ASpaceSite> Station;

	planet::Vec3d OutpostDir{1.0, 0.0, 0.0};

	// The places test: the outpost on foot, a word with someone, the flight to the station, an
	// automatic landing there, and a walk into its hall.
	bool bPlacesTest = false;
	int32 PlacesPhase = 0;
	int32 PlacesPictures = 0;
	double PlacesClock = 0.0;
	double PlacesLogAt = 0.0;
	int32 PlacesFailures = 0;

	UPROPERTY()
	TObjectPtr<ASkyAtmosphere> Atmosphere;

	UPROPERTY()
	TObjectPtr<AExponentialHeightFog> ValleyFog;

	UPROPERTY()
	TObjectPtr<class AVolumetricCloud> CloudActor;

	UPROPERTY()
	TObjectPtr<class UMaterialInstanceDynamic> CloudLook;

	// Home uses INDEX_NONE as its system place. Track the actor so a fresh
	// sky, including a sky first seen over Arden, always gets its climate.
	TWeakObjectPtr<const APlanetActor> AtmosphereBody;

	// Only set while we own an atmospheric ground-transmittance override.
	TOptional<float> InheritedGroundSunMin;

	UPROPERTY()
	TObjectPtr<ASkyLight> SkyLight;

	void UpdatePortraitLighting(const FVector& Eye, const FVector& ToSun, double Day,
		double Room, double DeltaSeconds, bool bTeleported);

	UPROPERTY(Transient)
	TObjectPtr<class URectLightComponent> PortraitBounce;
	UPROPERTY(Transient)
	TObjectPtr<class UPointLightComponent> PortraitGlint;
	TWeakObjectPtr<AActor> PortraitSubject;
	double PortraitAperture = 1.;
	FVector SkyLobe = FVector::ZeroVector;
	FVector SmoothLobe = FVector::ZeroVector;
	double SmoothIndoorFill = 0.;
	double BounceSampleTime = 0.;
	double PortraitSky = 0.;
	double PortraitRoom = 0.;
	double PortraitKey = 0.;
	double BounceTargetCd = 0.;
	double BounceCd = 0.;

	UPROPERTY()
	TObjectPtr<ACameraActor> Camera;

	/** The free-flying camera, when the game is being played and not taking screenshots. */
	UPROPERTY()
	TObjectPtr<ASpaceFlightPawn> Flyer;

	/** The player on foot, while walking. */
	UPROPERTY()
	TObjectPtr<ASpaceCharacter> Walker;

	UPROPERTY()
	TObjectPtr<ASpaceCrate> WalkTarget;

	bool bPropsPlaced = false;

	UPROPERTY()
	TObjectPtr<ASpaceShip> Ship;

	// The automatic ship test: which part it is on, the time in that part, and what was seen.
	bool bShipTest = false;

	// The bike test: ride out, turn, ride up the ramp into the ship, leave it there and fly.
	bool bBikeTest = false;
	int32 BikePhase = 0;
	int32 BikePictures = 0;
	double BikeClock = 0.0;
	double BikeLogAt = 0.0;
	int32 BikeFailures = 0;
	double BikeRodeM = 0.0;
	FVector BikeLastCm = FVector::ZeroVector;
	FVector BikeStowedAtM = FVector::ZeroVector;

	// The space test: take off, fire, climb, jump across the planet, to the sun and home again.
	bool bSpaceTest = false;
	int32 SpacePhase = 0;
	int32 SpacePictures = 0;
	double SpaceClock = 0.0;
	double SpaceLogAt = 0.0;
	int32 SpaceFailures = 0;
	planet::Vec3d SpaceAwayDir;

	/** The picture of the whole planet shown on the ship's map, drawn once on another thread. */
	struct FMapJob;
	TSharedPtr<FMapJob, ESPMode::ThreadSafe> MapJob;

	UPROPERTY()
	TObjectPtr<UTexture2D> MapTexture;
	int32 ShipPhase = 0;
	int32 ShipPictures = 0;
	double ShipClock = 0.0;
	double ShipChairWait = 0.0;
	bool bShipPortraitsDone = false;
	int32 ShipPortraitsTaken = 0;
	double ShipLogAt = 0.0;
	double ShipFloorErrorM = 0.0;
	double ShipTopAltitudeM = 0.0;
	double ShipCabinWorstM = 0.0;
	double ShipCruisedM = 0.0;
	bool bShipBoarded = false;
	bool bShipSeated = false;
	bool bShipStayedAboard = true;
	FVector ShipLeftAtCm = FVector::ZeroVector;

	// The automatic walk: how long it lasts (0 when not running), time since the ground was
	// found, and what has been seen so far.
	double WalkSeconds = 0.0;
	double WalkElapsed = 0.0;
	void LogPerformance(float DeltaSeconds);
	bool bLogPerformance = false;
	bool bCloudsFromSpace = false;
	bool bNearCloudDeck = false;
	int32 CloudModeSet = INDEX_NONE;
	int32 CloudQualitySet = INDEX_NONE;
	int32 CloudFilterSet = INDEX_NONE;
	bool bCirculation = false;
	double PerfSeconds = 0.0;
	double PerfGameMs = 0.0;
	double PerfRenderMs = 0.0;
	double PerfGpuMs = 0.0;
	double PerfDraws = 0.0;
	double PerfTriangles = 0.0;
	int32 PerfFrames = 0;
	double StandWaited = 0.0;
	double StandWaitReported = 0.0;
	double WalkGroundedSeconds = 0.0;
	double WalkMovingSeconds = 0.0;
	double WalkWorstFeetM = 0.0;
	double WalkJumpPeakM = 0.0;
	double WalkLogAt = 0.0;
	int32 WalkPictures = 0;
	bool bWalkCarried = false;
	bool bWalkDropped = false;
	double WalkPickedAt = -1.0;
	planet::Vec3d WalkStart{0.0, 0.0, 0.0};

	/** Where the view is, in metres from the planet's centre: what the planet is drawn for. */
	planet::Vec3d ViewPlanetM{0.0, 0.0, 0.0};

	planet::Vec3d SiteDir;
	TArray<FShot> Shots;
	FString ShotDir;
	FString PendingFile;
	int32 ShotIndex = 0;
	EShotPhase Phase = EShotPhase::Setup;
	bool bExitWhenDone = false;
	double PhaseStartSeconds = 0.0;
	double QuietSinceSeconds = 0.0;
	double StartSeconds = 0.0;
	// Frames drawn over the last seconds before a shot, for the frame rate reported with it.
	// The automatic descent: how long it lasts (0 when not running), how far along it is, and
	// the slowest frame and time spent waiting for the planet since the last picture.
	double DescentSeconds = 0.0;
	double DescentElapsed = 0.0;
	int32 DescentPictures = 0;
	int32 DescentSkipFrames = 0;
	double DescentWorstFrame = 0.0;
	double DescentBehindSeconds = 0.0;
	planet::Vec3d DescentTarget{0.0, 0.0, 0.0};

	double MeasureStartSeconds = 0.0;
	int32 MeasureFrames = 0;

	// Keep the large, native-only simulation state after all UPROPERTY
	// members. Generated UE property offsets are limited to 16 bits.
	FSpaceEconomy Economy;
	FSpaceGuestStay Stay;
	FSpaceArcadeCard GalleryCard;
	FSpaceStreetBook StreetBook;
	TMap<int32,FSpaceInventory> GuestBags;
	FSpaceGuestPause GuestPause;
	TWeakObjectPtr<ASpaceSite> GuestPlace;
	FVector GuestOrigin = FVector::ZeroVector;
	double GuestReminder = 0.;
	double GuestAlarm = 0.;
	void SaveReception(const TSharedRef<FJsonObject>& Root) const;
	void LoadReception(const TSharedPtr<FJsonObject>& Root);
	enum class ELuggage { Room, Desk, Office };
	void OpenGuestLuggage(const ASpaceSite& Place, int32 Address, ELuggage Access);
	void OpenGuestPlanner(ASpaceSite& Place, int32 Address);
	void OpenGuestFolio(ASpaceSite& Place, int32 Address);
	bool BeginGuestPause(ASpaceSite& Place, int32 Address, FSpaceGuestPause::EAction Activity);
	void TickGuestPause(float Seconds);
	FSpaceGuestRoute GuestRoute;
	TWeakObjectPtr<ASpaceNpc> GuestClerk;
	bool CanMarkSalon(const ASpaceSite& Place) const;
	void ClearGuestRoute();
	void TickGuestRoute(float DeltaSeconds);
	void GuestAlbumRows(FSpaceMenuPage& Page, ASpaceSite& Place, int32 Address, bool bAtWindow);
	SpaceSurvey::FBook SurveyBook;
	FSpaceFactions Factions;
	FSpaceWorld Sim;
	FSpaceSkills Skill;
	TSharedPtr<struct FSpaceStreetTalk> StreetTalk;
	void TickStreetTalk(float Dt);
	void JoinStreetTalk(ASpaceNpc* Speaker);
	bool StreetVotePage(FSpaceMenuPage& Page);
	void AskAboutStreetTalk(FSpaceMenuPage& Page);
	friend struct FSpaceStreetTake;
	friend struct FSpaceAvenueTake;
	TSharedPtr<struct FSpaceShuttle> StarlingRoute;
	int32 KeptPostmarks = 0; // preserve a player's cover when the optional kit is absent
	friend struct FSpaceShuttle;
	friend struct FSpaceShuttleTake;
	friend class FSpaceRainHouse;
	friend struct FSpaceRainTake;
	friend class FSpaceArcades;
	friend class FSpaceStreetLife;
	friend struct FSpaceArcadeTake;
};
