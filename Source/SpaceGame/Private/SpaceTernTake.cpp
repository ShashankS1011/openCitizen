#include "SpaceTernTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceSite.h"
#include "SpaceTernHouse.h"
#include "SpaceGuestStair.h"
#include "UnrealClient.h"

namespace TernTake
{
	constexpr int32 Crown = 50646;
	constexpr double Level = 4.08;
	constexpr double Hall = 2.482;
	constexpr double UpX = 6.403;
	constexpr double DownX = 8.564;

	static FVector Feet(ASpaceCharacter& Walker, FVector Up)
	{
		return Walker.GetActorLocation()-Up*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

bool FSpaceTernTake::Begin(ASpaceGameMode& Game, int32 Scenario, ASpaceSite& City,
	FVector& Start, FVector& Facing, FString& Note)
{
	using namespace TernTake;
	*this = FSpaceTernTake();
	Id = Scenario;
	Station = &City;
	Initial = Game.Books().Credits();
	BeforeMarks = Game.Guest().StampCount();
	bKept = Game.Guest().Stamped(Id==203 ? FSpaceGuestStay::EStudy::Book : FSpaceGuestStay::EStudy::Harbour);
	BeforeWash = Game.RoomUse().Washed();
	BeforeRest = Game.RoomUse().Rested();
	SpareCount = Game.Pack().Count(TEXT("spares"));
	const auto* Hotel = City.TernHouse() ? City.TernHouse()->Find(Crown) : nullptr;
	if (!Hotel) { Note = TEXT("Missing Tern House at Crown Quay"); return false; }
	if ((Id == 200 || Id == 203 || Id == 204)
		&& (Game.Guest().Host() || (Id == 203 && Game.Guest().Returned())))
	{
		Note = TEXT("A clean guest ledger is required for the transaction route");
		return false;
	}
	bFallback = ASpaceNpc::AreNpcsDisabled();
	Up = City.GetActorUpVector();
	auto World = [&](FVector P) { return City.ToWorld(Hotel->InSite(P)); };
	auto View = [&](FVector P, FVector Look, double Wait, const TCHAR* Frame=TEXT(""), EAct Action=EAct::Walk, int32 Number=0)
	{
		const FVector Floor = World(P);
		if (!Path.IsEmpty()) { Expected += FVector::VectorPlaneProject(Floor-Path.Last().At,Up).Size(); }
		Path.Add({Floor,World(Look),Frame,Wait,Action,Number});
	};
	auto Via = [&](double X, double Y, double Z=0.) { View({X,Y,Z},FVector::ZeroVector,0.); };
	auto Desk = [&](EAct Action, const TCHAR* Name)
	{
		const bool bBell = bFallback || Action == EAct::East || Action == EAct::Settle;
		const FVector To = bBell ? FVector(-.611,-.935,1.18) : FVector(.0,.111,1.531);
		View({.0,-2.045,.0},To,1.271,Name,Action);
	};
	auto Landing = [&](bool bDown)
	{
		if (!bDown) { Via(2.846,-1.934); Via(2.846,Hall); Via(UpX,Hall); }
		else { Via(2.846,Hall); Via(2.846,-1.934); }
	};
	auto Flight = [&](int32 From, bool bDown=false)
	{
		const double Low = Level*From;
		const double Mid = Low+Level*.5;
		const double High = Low+Level;
		const double A = bDown ? DownX : UpX;
		const double B = bDown ? UpX : DownX;
		Via(A,3.616,bDown ? High : Low);
		Via(A,7.252,Mid);
		Via(A,7.943,Mid);
		if (From == 0 && Id == 206)
		{
			View({B,7.943,Mid},{B,2.,High+1.541},1.042,TEXT("turn"));
		}
		else { Via(B,7.943,Mid); }
		Via(B,7.252,Mid);
		Via(B,3.616,bDown ? Low : High);
		Via(B,Hall,bDown ? Low : High);
	};
	auto Door = [&](int32 Number, EAct Act, const TCHAR* Frame)
	{
		const double X = Number%2 ? -4.479 : 4.479;
		const double Z = Level*(Number/100-1);
		View({X,Hall,Z},{X,1.358,Z+1.623},.969,Frame,Act,Number);
	};
	auto Album = [&](int32 Number)
	{
		const double Side = Number==201 ? -1. : 1.;
		const double Z = Number==201 ? Level : 2*Level;
		Via(Side*5.638,-5.637,Z); Via(Side*7.776,-5.695,Z);
		View({Side*7.776,-6.066,Z},FSpaceTernHouse::StudyAim(Crown,Number),1.477,
			Number==201 ? TEXT("book") : TEXT("model"),EAct::Folio,Number);
		View({Side*7.776,-6.066,Z},{Side*7.776,-3.164,Z+1.588},1.422,TEXT("stamps"));
		Via(Side*7.776,-5.695,Z); Via(Side*5.638,-5.637,Z); Via(Side*4.479,-4.538,Z);
	};
	// Paths correspond to the collision and visual probes in
	// Tools/sites/city_gen_v2/guesthouse/routes.py.
	switch (Id)
	{
	case 200:
		Note=TEXT("Street arrival, clerk, room key and deposit receipt");
		View({3.496,-14.1,-.036},{.0,-8.196,3.058},2.149,TEXT("front"));
		Via(.0,-11.33,-.036);
		View({.0,-8.827,.0},{.0,.6,2.168},1.641,TEXT("entrance"));
		View({.0,-4.839,.0},{-6.178,-4.167,1.594},1.633,TEXT("salon"));
		Desk(EAct::Lease,TEXT("clerk"));
		View({.0,-4.841,.0},{6.411,-4.148,1.711},1.669,TEXT("pilots"));
		Desk(EAct::Check,TEXT("receipt"));
		break;
	case 201:
		Note=TEXT("Pilots club, laundry and breakfast kitchen");
		View({-6.326,-4.795,.0},{-8.029,-6.384,1.246},1.659,TEXT("breakfast"));
		Via(-3.819,-4.84); Via(.0,-4.84); Via(4.198,-4.84);
		View({5.812,-4.922,.0},{7.116,-5.993,1.416},1.573,TEXT("chart"),EAct::Chart);
		Via(4.198,-4.84); Via(2.846,-4.84); Via(2.846,-1.934); Via(2.846,Hall);
		View({-1.521,Hall,.0},{-1.521,4.933,2.006},1.166,TEXT("service"));
		Via(-1.521,3.616);
		View({-1.521,5.049,.0},{1.473,7.586,1.411},1.583,TEXT("laundry"));
		Via(-1.521,3.616); Via(-1.521,Hall);
		View({-7.111,Hall,.0},{-7.111,5.225,2.018},1.088,TEXT("pantry"));
		Via(-7.111,3.616);
		View({-7.111,4.933,.0},{-7.827,7.724,1.379},1.985);
		break;
	case 202:
		Note=TEXT("Both doors must stop a visitor without a key");
		View({DownX,Hall,Level},{-6.623,Hall,Level+1.757},1.654,TEXT("hall"));
		Door(202,EAct::Lock,TEXT("occupied")); Via(4.479,Hall,Level);
		Door(201,EAct::Lock,TEXT("vacant")); Via(-4.479,Hall,Level);
		View({-1.371,Hall,Level},{-3.249,7.836,Level+1.883},1.822);
		break;
	case 203:
		Note=TEXT("First Light, from reception to the suite and photo lab, then back with the print");
		View({.0,-5.633,.0},{.0,.111,1.706},1.051,TEXT("lobby"));
		Desk(EAct::Find,TEXT("search"));
		Landing(false); Flight(0);
		Door(201,EAct::Pass,TEXT("key"));
		Via(-4.479,1.36,Level); Via(-4.479,-.994,Level);
		View({-4.479,-4.538,Level},{-7.378,-6.839,Level+1.306},1.737,TEXT("study"));
		Album(201);
		View({-4.479,-6.798,Level},{-4.419,-8.031,Level+1.159},1.735,TEXT("case"),EAct::Recover);
		Via(-4.479,-4.538,Level); Via(-4.479,-.994,Level); Via(-4.479,1.36,Level);
		Via(-4.479,Hall,Level); Via(UpX,Hall,Level); Flight(1);
		Via(1.544,Hall,2.*Level); Via(1.544,3.616,2.*Level);
		View({1.544,5.193,2.*Level},{-3.086,6.244,9.845},1.612,TEXT("studio"));
		View({.337,6.247,2.*Level},{.337,7.632,9.358},1.639,TEXT("bench"),EAct::Expose);
		View({.337,6.247,2.*Level},{.337,7.797,10.476},2.171,TEXT("print"),EAct::Print);
		Via(1.544,5.193,2.*Level); Via(1.544,3.616,2.*Level); Via(1.544,Hall,2.*Level);
		Via(DownX,Hall,2.*Level); Flight(1,true); Via(DownX,Hall,Level); Flight(0,true);
		Landing(true);
		Desk(EAct::Return,TEXT("family"));
		break;
	case 204:
		Note=TEXT("Independent after-hours check-in, east suite and key return");
		View({.0,-4.84,.0},{-.611,-.935,1.25},1.171,TEXT("folio"));
		Desk(EAct::East,TEXT("bell"));
		Landing(false); Flight(0); Via(UpX,Hall,Level); Flight(1);
		Door(302,EAct::Pass,TEXT("east"));
		Via(4.479,1.36,2.*Level); Via(4.479,-.994,2.*Level); Via(6.116,-.994,2.*Level);
		View({7.368,-.917,2.*Level},{9.141,.31,9.461},1.71,TEXT("bathroom"));
		View({7.368,-.917,2.*Level},{7.311,.654,9.157},1.354,TEXT("basin"),EAct::Wash);
		Via(6.116,-.994,2.*Level); Via(4.479,-.994,2.*Level);
		View({4.479,-4.538,2.*Level},{7.942,-6.119,9.332},1.726,TEXT("salon"));
		Album(302);
		Via(3.244,-4.538,2.*Level);
		View({1.789,-4.538,2.*Level},{1.659,-.133,9.253},1.942,TEXT("bedroom"));
		View({1.639,-2.512,2.*Level},{.294,-1.414,9.696},1.415,TEXT("controls"),EAct::Rest);
		Via(1.789,-4.538,2.*Level);
		View({1.823,-6.858,2.*Level},{1.791,-7.684,8.496},1.576,TEXT("luggage"),EAct::Pack);
		Via(1.789,-4.538,2.*Level);
		Via(3.244,-4.538,2.*Level); Via(4.479,-4.538,2.*Level); Via(4.479,-.994,2.*Level);
		Via(4.479,1.36,2.*Level); Via(4.479,Hall,2.*Level); Via(DownX,Hall,2.*Level);
		Flight(1,true); Via(DownX,Hall,Level); Flight(0,true); Landing(true);
		Desk(EAct::Settle,TEXT("late"));
		break;
	case 205:
		Note=TEXT("Library and harbour almanac");
		View({DownX,Hall,Level},{-3.173,Hall,Level+1.617},1.477,TEXT("landing"));
		Via(-1.371,Hall,Level);
		View({-1.371,4.349,Level},{-6.217,6.371,Level+1.614},1.532,TEXT("stacks"));
		Via(-5.21,4.349,Level); Via(-5.231,5.197,Level);
		View({-6.866,5.197,Level},{-6.866,6.649,4.963},1.899,TEXT("almanac"),EAct::Almanac);
		View({-5.231,5.197,Level},{1.865,6.622,5.848},1.766);
		break;
	case 206:
		Note=TEXT("Unbroken public route up six flights to the roof garden");
		View({2.846,Hall,.0},{7.989,4.414,1.943},1.336,TEXT("base"));
		Via(UpX,Hall); Flight(0); Via(UpX,Hall,Level); Flight(1);
		Via(UpX,Hall,2.*Level); Flight(2);
		View({DownX,.0,3.*Level},{-.584,.0,14.119},1.648,TEXT("roof"));
		View({2.314,-.323,3.*Level},{-5.688,5.774,14.232},1.753,TEXT("garden"));
		Via(-2.537,-1.41,3.*Level); Via(-4.834,-3.181,3.*Level);
		View({-5.144,-4.995,3.*Level},{-5.169,-5.963,13.898},1.468,TEXT("scope"),EAct::Telescope);
		View({-4.834,-3.181,3.*Level},{29.188,-63.283,16.861},2.3);
		break;
	case 207:
		// Deliberate start inside a private suite, as after a relocation.
		// Walk out without a key, wait clear and prove there is no re-entry.
		Note=TEXT("Unconditional egress from a private room, then automatic re-latch");
		View({-1.789,-4.538,2.*Level},{-1.617,-.97,9.413},1.391,TEXT("stranded"));
		Via(-3.244,-4.538,2.*Level); Via(-4.479,-4.538,2.*Level);
		View({-4.479,-.994,2.*Level},{-4.479,1.36,9.661},1.247,TEXT("exit"),EAct::Escape,301);
		Via(-4.479,1.36,2.*Level);
		View({-4.479,Hall,2.*Level},{-4.479,1.36,9.747},1.548,TEXT("latch"));
		Door(301,EAct::Lock,TEXT("private")); Via(-4.479,Hall,2.*Level);
		View({1.544,Hall,2.*Level},{1.544,6.951,9.978},1.539);
		break;
	default: return false;
	}
	Last = Start = Path[0].At;
	Facing = (Path[0].Face-Start-Up*157.).GetSafeNormal();
	return true;
}


void FSpaceTernTake::Next()
{
	++Leg;
	Dwell = Approach = Pressure = 0.;
	bArrived = bUse = false;
	Choice = 0;
}

void FSpaceTernTake::Photo(const FString& Directory, const FString& Label, bool bUI)
{
	if (Label.IsEmpty() || FScreenshotRequest::IsScreenshotRequested()) { return; }
	const int32 Stamp = Leg*32 + (bUI ? Choice+1 : 0);
	if (LastPhoto == Stamp) { return; }
	IFileManager::Get().MakeDirectory(*Directory,true);
	const FString Name = FString::Printf(TEXT("tern_%d_%s.png"),Id,*Label);
	FScreenshotRequest::RequestScreenshot(Directory / Name,bUI,false);
	LastPhoto = Stamp;
}

void FSpaceTernTake::Visit(ASpaceGameMode& Game, const FString& Directory, double Dt)
{
	using EPlate = FSpaceGuestStay::EPlate;
	const auto& Mark = Path[Leg];
	const auto A = Mark.Act;
	auto& Menu = Game.Menu();
	const auto& Key = Game.Guest();
	Dwell += Dt;
	if (A==EAct::Wash || A==EAct::Rest || A==EAct::Pack || (A==EAct::Settle && Choice>=2))
	{
		Room(Game,Directory,Dt);
		return;
	}
	if (Dwell > 4.)
	{
		Error = FString::Printf(TEXT("interaction stalled leg=%d choice=%d page=%s"),Leg,Choice,*Menu.Page().Title);
		return;
	}
	if (A == EAct::Recover || A == EAct::Expose)
	{
		const bool bDeveloping = A == EAct::Expose;
		const EPlate Want = bDeveloping ? EPlate::Developed : EPlate::Found;
		if (!Key.Owns(TernTake::Crown,201) || Key.Plate()!=Want) { return; }
		if (Dwell > .813) { ++Restored; Next(); }
		return;
	}
	if (!Menu.IsOpen()) { return; }
	if (A==EAct::Folio)
	{
		const bool bWest = Mark.Room==201;
		const auto Study = bWest ? FSpaceGuestStay::EStudy::Book : FSpaceGuestStay::EStudy::Harbour;
		if (!Key.Owns(TernTake::Crown,Mark.Room) || Key.CurrentStudy()!=Study ||
			Menu.Page().Title!=TEXT("The four brass wings"))
		{
			Error = TEXT("wrong study or guest"); return;
		}
		if (!bKept && Choice<2)
		{
			if (Key.Stamped(Study) || Key.StampCount()!=BeforeMarks)
			{
				Error = TEXT("a wrong answer earned a stamp"); return;
			}
			if (Dwell>.39 && Choice==1) { Photo(Directory,TEXT("retry"),true); }
			if (Dwell<.84) { return; }
			const TCHAR* Answer = !Choice ? bWest ? TEXT("A triangle") : TEXT("Two bridge pylons") :
				bWest ? TEXT("A circle") : TEXT("A striped lighthouse");
			if (!Menu.Find(Answer)) { Error = TEXT("missing album clue"); return; }
			Menu.Pick();
			++Choice;
			Dwell=0.;
			return;
		}
		if (!Key.Stamped(Study) || Key.StampCount()!=BeforeMarks+int32(!bKept))
		{
			Error = TEXT("stamp did not register"); return;
		}
		if (Dwell<.426) { return; }
		if (!Station.IsValid() || !Station->TernHouse() ||
			Station->TernHouse()->DisplayedStamps(TernTake::Crown)!=Key.StampCount())
		{
			Error = TEXT("the brass stamps never appeared"); return;
		}
		// A completed room should leave enough information to continue in
		// another district. A manned branch can also be pinned and unpinned.
		if (!bDirections && !Key.Stamped(FSpaceGuestStay::EStudy::Easel))
		{
			if (!Menu.Find(TEXT("The painter")) || !Menu.Page().Rows[Menu.Cursor()].Detail.Body.Contains(TEXT("room 201")))
			{
				Error = TEXT("no directions to the painter"); return;
			}
			if (!bMarked && Menu.Page().Rows[Menu.Cursor()].Right==TEXT("MARK"))
			{
				Menu.Pick();
				bMarked = true;
				Dwell = 0.;
				return;
			}
			if (bMarked)
			{
				// Let the real guide run for several frames before releasing it.
				if (Menu.Page().Rows[Menu.Cursor()].Right!=TEXT("CLEAR"))
				{
					Error = TEXT("salon marker not claimed"); return;
				}
				Menu.Pick();
				if (!Menu.Find(TEXT("The painter")) || Menu.Page().Rows[Menu.Cursor()].Right!=TEXT("MARK"))
				{
					Error = TEXT("salon marker not released"); return;
				}
			}
			bDirections = true;
		}
		if (!Menu.Find(bWest ? TEXT("The reader") : TEXT("The cartographer")) ||
			Menu.Page().Rows[Menu.Cursor()].Right!=TEXT("STAMPED"))
		{
			Error=TEXT("stamp missing from guest album"); return;
		}
		Photo(Directory,TEXT("album"),true);
		if (Dwell<1.16 || !Menu.Find(TEXT("Close album"))) { return; }
		Menu.Pick();
		bAnswered = !bKept && Choice==2;
		bInspected = !Menu.IsOpen();
		Next();
		return;
	}
	const bool bRead = A == EAct::Chart || A == EAct::Almanac || A == EAct::Telescope || A == EAct::Print;
	if (bRead)
	{
		const auto& Page = Menu.Page();
		const TCHAR* Title = A == EAct::Chart ? TEXT("A brass model") : A == EAct::Almanac ? TEXT("Spring tide") :
			A == EAct::Telescope ? TEXT("An early watch") : TEXT("First Light");
		if (Page.Rows.Num() != 3 || !Page.Rows[0].Left.StartsWith(Title)
			|| Page.Rows[0].Detail.Body.IsEmpty() || Page.Rows[1].Detail.Body.IsEmpty())
		{
			Error = TEXT("wrong or empty document");
			return;
		}
		if (Dwell > .493) { Photo(Directory,Mark.Photo + TEXT("_read"),true); }
		if (Dwell > 1.59 && Menu.Find(TEXT("Close")))
		{
			++Read;
			Menu.Pick();
			if (Menu.IsOpen()) { Error = TEXT("document did not close"); }
			Next();
		}
		return;
	}

	const bool bClerk = A != EAct::East && A != EAct::Settle && !bFallback;
	const bool bLease = A==EAct::Lease || A==EAct::Find || A==EAct::East;
	if (bClerk && (!Clerk.IsValid() || !Clerk->InDialogue() || Menu.Page().SpokenLine.IsEmpty())) { return; }
	const int32 Stage = Choice - (bClerk ? 1 : 0);
	const int32 Number = A==EAct::East || A==EAct::Settle ? 302 : 201;
	// Select the same live rows by their labels, then check the actual
	// game state after each choice. Never write ledger or wallet state.
	enum class EStep { Talk, Key, Ask, Give, Accept, Leave };
	EStep Step = EStep::Leave;
	const TCHAR* Label = A==EAct::Settle ? TEXT("Collect my luggage.") :
		bLease ? TEXT("Leave reception") : TEXT("Thanks. Safe travels.");
	if (Stage < 0)
	{
		Step = EStep::Talk;
		Label = A==EAct::Return ? TEXT("I have the restored print.") : bLease ?
			TEXT("Do you have a room?") : TEXT("About my room.");
	}
	else if (bLease && Stage==0)
	{
		Step = EStep::Key;
		Label = Number==201 ? TEXT("Room 201") : TEXT("Room 302");
	}
	else if (A==EAct::Find && Stage==1)
	{
		Step = EStep::Ask;
		Label = TEXT("Any lost property");
	}
	else if (A==EAct::Return && Stage==0)
	{
		Step = EStep::Give;
		Label = TEXT("Give the print");
	}
	else if (!bLease && Stage == (A == EAct::Return ? 1 : 0))
	{
		Step = EStep::Accept;
		Label = TEXT("Check out and return");
	}
	if (Dwell > .541 && (Step==EStep::Key || Step==EStep::Give || Step==EStep::Leave))
	{
		Photo(Directory,Mark.Photo+FString::Printf(TEXT("_page%d"),Choice),true);
	}
	const double Pause = bClerk ? (Step==EStep::Leave ? 2.405 : 1.624) : 1.059;
	if (Dwell < Pause || !Menu.Find(Label)) { return; }
	if (Step==EStep::Leave && !bLease && (Menu.Find(TEXT("Room ")) || Menu.Find(TEXT("Check out"))))
	{
		Error = TEXT("live debit or refund button on receipt"); return;
	}
	Menu.Pick();
	++Choice;
	Dwell = 0.;
	switch (Step)
	{
	case EStep::Talk:
		++Talk;
		break;
	case EStep::Key:
		if (!Key.Owns(TernTake::Crown,Number) || Key.Held()!=120 || Game.Books().Credits()!=Initial-120)
		{
			Error = TEXT("key or deposit incorrect"); return;
		}
		++Paid;
		break;
	case EStep::Ask:
		if (Key.Plate()!=EPlate::Looking) { Error = TEXT("plate search not accepted"); return; }
		++Restored;
		break;
	case EStep::Give:
		if (Key.Plate()!=EPlate::None || !Key.Returned()) { Error = TEXT("print was not returned"); return; }
		++Restored;
		break;
	case EStep::Accept:
		if (Key.Host() || Key.Held() || Game.Books().Credits()!=Initial)
		{
			Error = TEXT("wrong check-out credit"); return;
		}
		++Refunded;
		break;
	case EStep::Leave:
		if (A==EAct::Settle) { break; }
		if (Menu.IsOpen()) { Error = TEXT("cannot leave ledger"); return; }
		Next();
		break;
	}
}


void FSpaceTernTake::Walk(ASpaceGameMode& Game, ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	using namespace TernTake;
	using ETask = FSpaceTernHouse::ETask;
	ASpaceCharacter::FCommands Input;
	Walker.Script = Input;
	auto* City = Station.Get();
	if (Finished() || !Path.IsValidIndex(Leg)) { return; }
	if (!City || !City->TernHouse()) { Error = TEXT("guest house streamed away"); return; }
	const auto& Mark = Path[Leg];
	const auto A = Mark.Act;
	const FVector Foot = Feet(Walker,Up);
	const FVector Delta = FVector::VectorPlaneProject(Mark.At-Foot,Up);
	const FVector Previous = Leg ? Path[Leg-1].At : Mark.At;
	const FVector Flat = FVector::VectorPlaneProject(Mark.At-Previous,Up);
	const double T = FMath::Clamp((Foot-Previous).Dot(Flat)/FMath::Max(1.,Flat.SizeSquared()),.0,1.);
	const double ErrorZ = FMath::Abs(Up.Dot(Foot-Previous-(Mark.At-Previous)*T));
	if (ErrorZ > WorstFloor) { WorstFloor = ErrorZ; WorstLeg = Leg; }
	WorstJump = FMath::Max(WorstJump,(Foot-Last).Size());
	if (Id==203 || Id==204 || Id==206)
	{
		// In addition to the route's unchanged absolute height limit,
		// measure the rounded capsule against each actual tread. The toe
		// reaches the next riser before crossing that waypoint's centre.
		const auto* Branch=City->TernHouse()->Find(Crown);
		if (!Branch) { Error=TEXT("missing stair host"); return; }
		const auto SiteCm=City->GetActorTransform().InverseTransformPositionNoScale(Foot);
		const auto P=Branch->FromSite(FVector(SiteCm.X,-SiteCm.Y,SiteCm.Z)*.01);
		if (TernStair::OnFlight(P.X,P.Y,P.Z))
		{
			const double R=Walker.GetCapsuleComponent()->GetScaledCapsuleRadius()*.01;
			const double Support=TernStair::Support(P.X,P.Y,P.Z,R);
			TreadError=FMath::Max(TreadError,std::abs(P.Z-Support)*100.);
			const double ViewPitch=FMath::RadiansToDegrees(Walker.LookPitchRad());
			HighestPitch=FMath::Max(HighestPitch,ViewPitch);
			LowestPitch=FMath::Min(LowestPitch,ViewPitch);
			++TreadFrames;
		}
		bool Waiting=false;
		for (AActor* Person : City->Folk())
		{
			if (!IsValid(Person) || Person->IsHidden() ||
				FVector::DistSquared(Person->GetActorLocation(),Foot)>FMath::Square(437.)) { continue; }
			const auto* Local=Cast<ASpaceNpc>(Person);
			if (Local && Local->IsCalmAndStationary() && Local->StopTimeLeft()>.71 &&
				City->TernHouse()->Passage(*City,Local->FloorPoint()))
			{
				Waiting=true;
				break;
			}
		}
		IdleTime=Waiting ? IdleTime+Dt : 0.;
		LongestIdle=FMath::Max(LongestIdle,IdleTime);
	}
	Travel += FVector::VectorPlaneProject(Foot-Last,Up).Size();
	Height = FMath::Max(Height,(Foot-Path[0].At).Dot(Up));
	Last = Foot;
	Clock += Dt;
	Approach += Dt;
	if (bUse) { Visit(Game,Directory,Dt); return; }
	if (Game.Menu().IsOpen()) { Error = TEXT("unexpected menu"); return; }
	if (Approach > Mark.Hold + 7.1 + Flat.Size()/98.)
	{
		Error = FString::Printf(TEXT("blocked on leg %d, %.0f cm from mark"),Leg,Delta.Size()); return;
	}
	const bool bLook = Mark.Hold > 0.;
	const auto* Hotels = City->TernHouse();
	const FVector Eye = Walker.InteractionHeadCm();
	const FVector Aim = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(Aim,Up).GetSafeNormal();
	const FVector Right = Up.Cross(Ahead);
	const bool bStaff = !bFallback && (A==EAct::Check || A==EAct::Lease || A==EAct::Find || A==EAct::Return);
	if (bStaff && !Clerk.IsValid())
	{
		for (const auto& Actor : City->Folk())
		{
			auto* Npc = Cast<ASpaceNpc>(Actor.Get());
			if (IsValid(Npc) && (Npc->WorkPost() - Mark.At).SizeSquared() < 301.*301.
				&& Hotels->Job(*City,Npc->WorkPost()) == FSpaceTernHouse::EPost::Clerk)
			{
				Clerk = Npc;
				break;
			}
		}
	}
	bArrived |= Delta.Size() < (bLook ? 7.1 : 11.8);
	FVector Target = Aim;
	if (!bArrived)
	{
		const FVector D = Delta.GetSafeNormal();
		const double Speed = FMath::Clamp(Delta.Size()/(bLook ? 54. : 36.),.2,1.);
		Input.bWalk = true;
		Input.Forward = D.Dot(Ahead)*Speed;
		Input.Right = D.Dot(Right)*Speed;
		const double Slope = (Mark.At-Previous).Dot(Up)/FMath::Max(Flat.Size(),1.);
		Target = (D + Up*(Slope*.529-.055)).GetSafeNormal();
	}
	if (bLook && (bArrived || Delta.Size() < 121.))
	{
		const FVector Focus = bStaff && Clerk.IsValid() ? Clerk->TalkPoint() : Mark.Face;
		Target = (Focus-Eye).GetSafeNormal();
	}
	const double Limit = 2.899*Dt;
	auto Pitch = [&](FVector V) { return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.)); };
	Input.YawRad = FMath::Clamp(FMath::Atan2(Target.Dot(Right),Target.Dot(Ahead)),-Limit,Limit);
	Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(Aim),-Limit,Limit);
	if (bArrived && !bLook) { Next(); }
	else if (bArrived && (Aim.Dot(Target) > .9963 || Pressure > 0.))
	{
		Dwell += Dt;
		if (Dwell > Mark.Hold*.71) { Photo(Directory,Mark.Photo); }
		if (Dwell > Mark.Hold)
		{
			if (A==EAct::Walk) { Next(); }
			else if (A==EAct::Lock || A==EAct::Pass || A==EAct::Escape)
			{
				const int32 Index = City->SlidingDoors().IndexOfByPredicate([&](const auto& Door)
				{
					return Door.GuestRoom==Mark.Room && Door.GuestPlot==Crown;
				});
				if (Index == INDEX_NONE) { Error = TEXT("missing private door"); return; }
				const auto& Door = City->SlidingDoors()[Index];
				if (!Door.bUsesTier3DoorMesh || !IsValid(Door.LeafA) || !Door.LeafA->GetStaticMesh() ||
					Door.LeafA->GetStaticMesh()->GetName()!=TEXT("SM_th01_door"))
				{
					Error = TEXT("wrong door mesh"); return;
				}
				if (A==EAct::Lock)
				{
					if (!Door.bLocked || Door.OpenAlpha>.005f || !Door.bLeavesBlocking ||
						!Door.LeafA->IsCollisionEnabled() || City->ToggleSlidingDoor(Index) || City->CommandSlidingDoor(Index,true))
					{
						Error = TEXT("private door unsecured"); return;
					}
					// Walk directly against the leaf, not just its logical flag.
					const FVector Out = City->GetActorTransform().TransformVectorNoScale(Door.NormalLocal);
					const double Gap = (Foot-City->GetActorTransform().TransformPositionNoScale(Door.OriginLocalCm)).Dot(Out);
					if (Gap < 25.) { Error = TEXT("passed through a locked door"); return; }
					Pressure += Dt;
					if (Pressure < 1.2)
					{
						Input.bWalk = true;
						Input.Forward = -Out.Dot(Ahead);
						Input.Right = -Out.Dot(Right);
					}
					else if (Gap > 68.) { Error = TEXT("lock contact not reached"); return; }
					else { ++Checked; Next(); }
				}
				else if (Door.OpenAlpha >= .97f && !Door.bLeavesBlocking && !Door.bLocked)
				{
					if (A==EAct::Escape ? (!Door.bGuestExit || Game.Guest().Owns(Crown,Mark.Room))
						: !Game.Guest().Owns(Crown,Mark.Room))
					{
						Error = TEXT("incorrect authorisation"); return;
					}
					++Passed;
					Next();
				}
			}
			else
			{
				const ETask Kind = A==EAct::Chart ? ETask::Orrery : A==EAct::Almanac ? ETask::TideTables :
					A==EAct::Telescope ? ETask::Lookout : A==EAct::Recover ? ETask::Case : A==EAct::Expose ? ETask::Lab :
					A==EAct::Print ? ETask::Album : A==EAct::Wash ? ETask::Basin :
					A==EAct::Rest ? ETask::Room : A==EAct::Pack ? ETask::Luggage : A==EAct::Folio ? ETask::Folio : ETask::Desk;
				if (bStaff ? (Clerk.IsValid() && Walker.IsFocusingOn(Clerk.Get())) :
					(Walker.IsFocusingOn(City) && Hotels->Target(*City,Walker).Task==Kind))
				{
					Input.bUse = bUse = true;
					Dwell = 0.;
				}
			}
		}
	}
	Walker.Script = Input;
}

bool FSpaceTernTake::Finish(ASpaceGameMode& Game, ASpaceCharacter& Walker, FString& Note) const
{
	Walker.Script = ASpaceCharacter::FCommands();
	if (!Station.IsValid() || Path.IsEmpty()) { return false; }
	const FVector Delta = TernTake::Feet(Walker,Up)-Path.Last().At;
	const double Gap = FVector::VectorPlaneProject(Delta,Up).Size();
	const double LastZ = Delta.Dot(Up);
	const double View = Walker.LookDirection().Dot((Path.Last().Face-Walker.InteractionHeadCm()).GetSafeNormal());
	const int64 Diff = static_cast<int64>(Game.Books().Credits()) - Initial;
	const bool bTrip = Id==200 || Id==203 || Id==204;
	const int32 Interviews = !bFallback && (Id==200 || Id==203) ? 2 : 0;
	const int32 Witnessed = Id==201 || Id==203 || Id==205 || Id==206 ? 1 : 0;
	const bool bBalanced = Diff==0 && Paid==Refunded && Paid==(bTrip?1:0) && (!bTrip || !Game.Guest().Held());
	const bool bServiced = Id!=204 || (bTapSeen && bConfirmed && Game.RoomUse().Washed()==BeforeWash+1
		&& Game.RoomUse().Rested()==BeforeRest+1 && BreakTime>12.34 && Transfers==2
		&& Game.Pack().Count(TEXT("spares"))==SpareCount);
	const bool bAlbum = (Id!=203 && Id!=204) || (bInspected && (bAnswered || bKept)
		&& Game.Guest().StampCount()==BeforeMarks+int32(!bKept));
	const bool bPitch = !(Id==203 || Id==204 || Id==206) || (TreadFrames>30 && TreadError<23.
		&& HighestPitch>7. && (Id==206 || LowestPitch<-9.) && LongestIdle<2.5);
	const bool bComplete = bAlbum && bServiced && bPitch && Error.IsEmpty() && Leg==Path.Num() && Gap<24. && FMath::Abs(LastZ)<19. && View>.968
		&& !Walker.GetCharacterMovement()->IsFalling() && WorstFloor<34. && WorstJump<143.
		&& Travel>Expected*.912 && Travel<Expected*1.299 && Talk==Interviews && bBalanced && Read==Witnessed
		&& Checked==(Id==202 ? 2 : Id==207 ? 1 : 0) && Passed==((Id==203 || Id==204 || Id==207) ? 1 : 0)
		&& (Id!=203 || (Game.Guest().Returned() && Restored==4)) && (Id!=206 || Height>1208.);
	const TCHAR* const Test[] = {TEXT("reception"),TEXT("club"),TEXT("secured"),TEXT("first_light"),TEXT("afterhours"),TEXT("tides"),TEXT("telescope"),TEXT("egress")};
	Note += FString::Printf(TEXT(", %s=%d walk=%d/%d %.1fm rise=%.2fm xy=%.1f z=%+.1f view=%.3f max_floor=%.1f@%d jump=%.1f clerk=%d issue=%d refund=%d net=%lld locks=%d pass=%d read=%d plate=%d secs=%.1f prompt=%s %s"),
		Test[Id-200],bComplete,Leg,Path.Num(),Travel*.01,Height*.01,Gap,LastZ,View,WorstFloor,WorstLeg,WorstJump,Talk,Paid,Refunded,
		static_cast<long long>(Diff),Checked,Passed,Read,Restored,Clock,*Walker.FocusPrompt(),*Error);
	if (Id==203 || Id==204 || Id==206)
	{
		Note += FString::Printf(TEXT(", tread=%.1fcm frames=%d pitch=%.1f..%.1f idle=%.2fs"),TreadError,TreadFrames,LowestPitch,HighestPitch,LongestIdle);
	}
	if (Id==203 || Id==204)
	{
		Note += FString::Printf(TEXT(", album=%d retry=%d stamps=%d directions=%d marker=%d"),bAlbum,bAnswered,Game.Guest().StampCount(),bDirections,bMarked);
	}
	if (Id==204)
	{
		Note += FString::Printf(TEXT(", washed=%d rested=%d %.2fs luggage=%d"),
			Game.RoomUse().Washed()-BeforeWash,Game.RoomUse().Rested()-BeforeRest,BreakTime,Transfers);
	}
	if (!bComplete && Game.Menu().IsOpen()) { Game.Menu().Close(); }
	return bComplete;
}


void FSpaceTernTake::Room(ASpaceGameMode& Game, const FString& Directory, double Dt)
{
	using namespace TernTake;
	const auto A = Path[Leg].Act;
	auto& Menu = Game.Menu();
	const auto& Pause = Game.RoomUse();
	if (A==EAct::Wash)
	{
		bTapSeen |= Pause.TapAt(Crown,302);
		if (bTapSeen && Dwell>.83)
		{
			Choice = 1;
			Photo(Directory,TEXT("water"),true);
		}
		if (Pause.Washed()>BeforeWash && Dwell>=4.) { Next(); }
		else if (Dwell>5.71) { Error = TEXT("tap did not run"); }
		return;
	}
	if (A==EAct::Rest && bConfirmed)
	{
		BreakTime += Dt;
		if (Pause.Rested()>BeforeRest && !Pause.Active()) { Next(); }
		else if (!Pause.Active() || Menu.IsOpen() || BreakTime>14.1) { Error = TEXT("rest interrupted"); }
		return;
	}
	if (Dwell>4.) { Error = TEXT("room action stalled"); return; }
	if (!Menu.IsOpen() || Dwell<.738) { return; }
	if (A==EAct::Rest)
	{
		if (Choice==0)
		{
			if (Pause.Active() || !Menu.Find(TEXT("Plan your departure"))
				|| Menu.Page().Rows[Menu.Cursor()].Detail.Stats.IsEmpty() || !Menu.Page().Status.Contains(TEXT("Meridian")))
			{
				Error = TEXT("no clock or departure board"); return;
			}
			Photo(Directory,TEXT("departure"),true);
			if (Dwell<1.6) { return; }
			if (!Menu.Find(TEXT("Rest for 15 minutes"))) { Error = TEXT("no rest option"); return; }
			Menu.Pick();
			++Choice;
			Dwell = 0.;
			return;
		}
		if (Pause.Active() || Menu.Cursor()!=0 || !Menu.Find(TEXT("Begin rest")))
		{
			Error = TEXT("no confirmation step"); return;
		}
		Menu.Pick();
		bConfirmed = !Menu.IsOpen() && Pause.Action()==FSpaceGuestPause::EAction::Rest;
		if (!bConfirmed) { Error = TEXT("rest never started"); }
		return;
	}

	const bool bInRoom = A==EAct::Pack;
	const auto* Bag = Game.LeftLuggage(Crown);
	if (!Bag || !Menu.Page().bTwoPane || (bInRoom ? !Game.Guest().Owns(Crown,302) : Game.Guest().Host()!=0))
	{
		Error = TEXT("lost custody of luggage"); return;
	}
	if (Transfers==(bInRoom ? 0 : 1))
	{
		if (!Menu.Find(TEXT("Spare parts")))
		{
			Error = TEXT("missing test item"); return;
		}
		if (!bInRoom && Menu.Page().Rows[Menu.Cursor()].Column==0)
		{
			if (Menu.Page().Rows[Menu.Cursor()].Act) { Error = TEXT("front desk accepted a new deposit"); return; }
			Menu.Right();
		}
		const auto& Row = Menu.Page().Rows[Menu.Cursor()];
		if (!Row.Left.StartsWith(TEXT("Spare parts")) || Row.Column!=(bInRoom ? 0 : 1) || !Row.Act)
		{
			Error = TEXT("transfer to wrong pane"); return;
		}
		Menu.Pick();
		++Transfers;
		++Choice;
		Dwell = 0.;
	}
	else
	{
		const int32 Want = bInRoom ? 1 : 0;
		if (Game.Pack().Count(TEXT("spares"))!=SpareCount-Want || Bag->Count(TEXT("spares"))!=Want)
		{
			Error = TEXT("missing or duplicated bag"); return;
		}
		Photo(Directory,bInRoom ? TEXT("stored") : TEXT("collected"),true);
		if (Dwell<1.407 || !Menu.Find(TEXT("Done"))) { return; }
		Menu.Pick();
		if (Menu.IsOpen()) { Error = TEXT("luggage would not close"); return; }
		Next();
	}
}

