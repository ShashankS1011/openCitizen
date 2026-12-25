#include "SpaceDailyTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceDailySets.h"
#include "SpaceDailyStreet.h"
#include "SpaceProps.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "SpaceTownsfolk.h"

namespace
{
	using SpaceDaily::EAct;

	enum class EKind : uint8 { Stand, Walk, Table, Bench, Counter, Staff, Panel, Floor, Talk, Alert, Wall, Rail, Edge, Pair, Back, Live, Ring };

	/** Along is to the camera's left, Near towards it, Turn from facing it. */
	struct FCast { int32 Stage; const TCHAR* Role; EKind Kind; double Along, Near, Turn; EAct Acts[4]; int32 Peer = -1; double High = 0.; };

	const FCast Casts[] = {
		{772, TEXT("guard"), EKind::Stand, -230., 0., 20., {EAct::GunChest, EAct::GunDownBelt}},
		{772, TEXT("guard"), EKind::Stand, -115., 0., -15., {EAct::GunDown, EAct::GunCradle}},
		{772, TEXT("guard"), EKind::Stand, 0., 0., 10., {EAct::GunCradle, EAct::GunStacked}},
		{772, TEXT("guard"), EKind::Stand, 115., 0., -10., {EAct::GunShoulder, EAct::GunChestLow}},
		{772, TEXT("guard"), EKind::Stand, 230., 0., -25., {EAct::GunStacked, EAct::GunShoulder}},

		{773, TEXT("guard"), EKind::Walk, -230., 0., 0., {EAct::GunChest}},
		{773, TEXT("guard"), EKind::Walk, -110., 60., 0., {EAct::GunDown}},
		{773, TEXT("guard"), EKind::Walk, 0., 0., 0., {EAct::GunCradle}},
		{773, TEXT("guard"), EKind::Walk, 115., 70., 0., {EAct::GunShoulder}},
		{773, TEXT("guard"), EKind::Walk, 230., 0., 0., {EAct::GunDownBelt}},

		{774, TEXT("guard"), EKind::Alert, -170., 0., 45., {EAct::GunChest, EAct::GunStacked}},
		{774, TEXT("guard"), EKind::Alert, -55., 0., 10., {EAct::GunDown, EAct::GunCradle}},
		{774, TEXT("guard"), EKind::Alert, 60., 0., -20., {EAct::GunShoulder, EAct::GunChestLow}},
		{774, TEXT("guard"), EKind::Alert, 175., 0., -50., {EAct::GunCradle, EAct::GunDown}},

		{775, TEXT("colonist"), EKind::Walk, -230., 0., 0., {EAct::Pockets, EAct::EatRoll}},
		{775, TEXT("trader"), EKind::Walk, -110., 70., 0., {EAct::CarryBag}},
		{775, TEXT("colonist"), EKind::Walk, 0., 0., 0., {EAct::BehindBack, EAct::ReadPad}},
		{775, TEXT("mechanic"), EKind::Walk, 115., 80., 0., {EAct::CarryToolbox}},
		{775, TEXT("colonist"), EKind::Walk, 230., 0., 0., {EAct::CarryCup}},

		{776, TEXT("colonist"), EKind::Stand, -230., 0., 15., {EAct::Pockets, EAct::Tidy, EAct::SipCup}},
		{776, TEXT("colonist"), EKind::Stand, -115., 0., 25., {EAct::ReadPad, EAct::HoldElbow, EAct::Stretch}},
		{776, TEXT("trader"), EKind::Stand, 0., 0., 0., {EAct::ShiftBag, EAct::RestBag}},
		{776, TEXT("colonist"), EKind::Stand, 115., 0., -20., {EAct::EatRoll, EAct::BehindBack, EAct::CallEar}},
		{776, TEXT("mechanic"), EKind::Stand, 230., 0., -20., {EAct::RestToolbox, EAct::ShiftToolbox}},

		{777, TEXT("colonist"), EKind::Table, -250., 0., 35., {EAct::TableDrink, EAct::TableFlask, EAct::TableWait}},
		{777, TEXT("colonist"), EKind::Table, -85., 0., -5., {EAct::TableBowl, EAct::TableElbows, EAct::TableRoll}},
		{777, TEXT("trader"), EKind::Table, 85., 0., 5., {EAct::TablePlate, EAct::TableTalkCup, EAct::TableTalkCup}},
		{777, TEXT("colonist"), EKind::Table, 250., 0., -35., {EAct::TablePad, EAct::TableTea, EAct::TableGlass}},

		{778, TEXT("trader"), EKind::Staff, -210., -40., 0., {EAct::Wipe, EAct::PourDrink, EAct::Serve}},
		{778, TEXT("trader"), EKind::Staff, -70., -40., 0., {EAct::PolishGlass, EAct::Till, EAct::StaffLean}},
		{778, TEXT("trader"), EKind::Staff, 70., -40., 0., {EAct::PourDrink, EAct::Stock, EAct::PolishGlass}},
		{778, TEXT("trader"), EKind::Staff, 210., -40., 0., {EAct::Serve, EAct::Wipe, EAct::Till}},

		{779, TEXT("colonist"), EKind::Counter, -150., 0., 40., {EAct::BarDrink, EAct::BarTalk, EAct::BarLean}},
		{779, TEXT("colonist"), EKind::Counter, -61., -74., 40., {EAct::BarLean, EAct::BarPoint, EAct::BarWait}},
		{779, TEXT("trader"), EKind::Counter, 150., 0., -40., {EAct::BarWait, EAct::BarTea, EAct::BarPoint}},
		{779, TEXT("colonist"), EKind::Counter, 61., -74., -40., {EAct::BarPoint, EAct::BarMug, EAct::BarLean}},

		{780, TEXT("mechanic"), EKind::Panel, -300., 0., 105., {EAct::PanelDriver, EAct::PanelScan, EAct::PanelThink}},
		{780, TEXT("mechanic"), EKind::Panel, -120., 0., 105., {EAct::PanelShield, EAct::PanelPress, EAct::PanelWipe}},
		{780, TEXT("mechanic"), EKind::Panel, 70., 0., 105., {EAct::PanelWrench, EAct::PanelLamp, EAct::PanelList}},
		{780, TEXT("mechanic"), EKind::Stand, 230., 0., -15., {EAct::Sweep, EAct::CheckList, EAct::CountCrates}},
		{780, TEXT("mechanic"), EKind::Stand, 350., 0., -40., {EAct::CountCrates, EAct::PadReport, EAct::RollShoulder}},

		{781, TEXT("mechanic"), EKind::Floor, -230., 0., 40., {EAct::FloorWrench, EAct::FloorScan}},
		{781, TEXT("mechanic"), EKind::Floor, -80., 0., 30., {EAct::FloorWeld, EAct::FloorBrush}},
		{781, TEXT("mechanic"), EKind::Floor, 80., 0., -30., {EAct::FloorFit, EAct::FloorLamp}},
		{781, TEXT("mechanic"), EKind::Floor, 230., 0., -40., {EAct::FloorPad, EAct::FloorBox}},

		{782, TEXT("colonist"), EKind::Talk, -240., 0., 60., {EAct::TalkHands, EAct::TalkPocket, EAct::TalkOne}, 1},
		{782, TEXT("trader"), EKind::Talk, -130., 0., -60., {EAct::TalkCrossed, EAct::TalkOne, EAct::TalkHip}, 0},
		{782, TEXT("colonist"), EKind::Talk, 70., 0., 75., {EAct::TalkCup, EAct::TalkHip, EAct::TalkHands}, 3},
		{782, TEXT("colonist"), EKind::Talk, 135., -75., 0., {EAct::TalkOne, EAct::TalkCrossed, EAct::TalkPocket}, 4},
		{782, TEXT("mechanic"), EKind::Talk, 205., 0., -75., {EAct::TalkPocket, EAct::TalkHands, EAct::TalkCrossed}, 2},

		// Trades: noisy, heavy and wet.
		// (Each at their own work, and turned so that one sees the tool on it: from behind it was four backs.)
		{831, TEXT("mechanic"), EKind::Panel, -300., 0., 84., {EAct::PanelGrind, EAct::PanelBuff}, 0},
		{831, TEXT("mechanic"), EKind::Panel, -90., 0., 100., {EAct::PanelHeave, EAct::PanelWrench}, 2},
		{831, TEXT("mechanic"), EKind::Panel, 60., 0., 112., {EAct::PanelShield}, 1},
		{831, TEXT("mechanic"), EKind::Panel, 270., 0., 86., {EAct::PanelPaint}, 3},

		{832, TEXT("mechanic"), EKind::Stand, -230., 0., 15., {EAct::Mop}},
		{832, TEXT("mechanic"), EKind::Stand, -90., 0., -15., {EAct::StretchUp, EAct::StretchTwist}},
		{832, TEXT("colonist"), EKind::Stand, 90., 0., 10., {EAct::EatBox}},
		{832, TEXT("mechanic"), EKind::Stand, 230., 0., -20., {EAct::HoseCoil}},

		{833, TEXT("trader"), EKind::Staff, -210., -40., 0., {EAct::CookPan}},
		{833, TEXT("trader"), EKind::Staff, -70., -40., 0., {EAct::Chop}},
		{833, TEXT("trader"), EKind::Staff, 70., -40., 0., {EAct::PolishRow, EAct::ShelfSort}},
		{833, TEXT("trader"), EKind::Staff, 210., -40., 0., {EAct::ShelfSort, EAct::PolishRow}},

		{834, TEXT("colonist"), EKind::Wall, -270., 40., 0., {}, 0},
		{834, TEXT("colonist"), EKind::Wall, -110., 40., 0., {}, 1},
		{834, TEXT("colonist"), EKind::Rail, 60., -90., 0., {}},
		{834, TEXT("mechanic"), EKind::Edge, 210., 40., 0., {}, -1, 63.},
		{834, TEXT("colonist"), EKind::Edge, 350., 40., 0., {}, -1, 47.},

		{835, TEXT("colonist"), EKind::Pair, -152., 0., 90., {}, 1},
		{835, TEXT("trader"), EKind::Pair, -48., 0., -90., {}, 0},
		{835, TEXT("mechanic"), EKind::Pair, 48., 0., 90., {}, 3},
		{835, TEXT("colonist"), EKind::Pair, 152., 0., -90., {}, 2},

		{836, TEXT("colonist"), EKind::Stand, -180., 0., 12., {EAct::NodHand, EAct::Pardon}},
		{836, TEXT("trader"), EKind::Live, -60., 0., -12., {}},
		{836, TEXT("colonist"), EKind::Back, 60., 60., 0., {EAct::BackOff}},
		{836, TEXT("mechanic"), EKind::Back, 180., 60., 0., {EAct::BackOffOne}},

		{837, TEXT("colonist"), EKind::Bench, -170., 0., 80., {EAct::BenchEdge, EAct::BenchLean}},
		{837, TEXT("colonist"), EKind::Floor, -78., 0., -90., {EAct::KneelFriend}},
		{837, TEXT("trader"), EKind::Talk, 60., 0., 75., {EAct::ArgueJab, EAct::ArguePalms}, 3},
		{837, TEXT("mechanic"), EKind::Talk, 165., 0., -75., {EAct::ArguePalms, EAct::ArgueJab}, 2},

		{838, TEXT("mechanic"), EKind::Walk, -170., 0., 0., {EAct::TallyWalk}},
		{838, TEXT("colonist"), EKind::Walk, -60., 60., 0., {EAct::EatBox}},
		// (Two talking; a third comes up, they make room, and the third goes on again before them.)
		{838, TEXT("colonist"), EKind::Ring, 48., 0., 70., {}},
		{838, TEXT("trader"), EKind::Ring, 152., 0., -70., {}},
		{838, TEXT("mechanic"), EKind::Ring, 130., -430., 0., {}},

		{839, TEXT("colonist"), EKind::Live, -190., 60., 10., {}},
		{839, TEXT("colonist"), EKind::Bench, -60., 0., -10., {EAct::BenchRest, EAct::BenchFlask}},
		{839, TEXT("trader"), EKind::Live, 60., 60., 5., {}},
		{839, TEXT("mechanic"), EKind::Live, 190., 60., -10., {}},

		{1775, TEXT("colonist"), EKind::Walk, -230., 0., 0., {EAct::LookAround, EAct::PocketJacket}},
		{1775, TEXT("trader"), EKind::Walk, -110., 70., 0., {EAct::BagsTwo}},
		{1775, TEXT("colonist"), EKind::Walk, 0., 0., 0., {EAct::HandsFront, EAct::WristCheck}},
		{1775, TEXT("mechanic"), EKind::Walk, 115., 80., 0., {EAct::TextPad}},
		{1775, TEXT("colonist"), EKind::Walk, 230., 0., 0., {EAct::ThumbsBelt, EAct::TalkPocket}},

		{1776, TEXT("colonist"), EKind::Stand, -230., 0., 15., {EAct::WristCheck, EAct::HandsFront}},
		{1776, TEXT("colonist"), EKind::Stand, -115., 0., 25., {EAct::BagFront, EAct::Wave}},
		{1776, TEXT("trader"), EKind::Stand, 0., 0., 0., {EAct::HipOne, EAct::SipFlask, EAct::Crossed}},
		{1776, TEXT("colonist"), EKind::Stand, 115., 0., -50., {EAct::ShopThink, EAct::ShopPoint}},
		{1776, TEXT("colonist"), EKind::Stand, 230., 0., -60., {EAct::ShopBag, EAct::ShopLean}},

		{1777, TEXT("colonist"), EKind::Bench, -250., 0., 35., {EAct::BenchRest, EAct::BenchPad, EAct::BenchLean}},
		{1777, TEXT("colonist"), EKind::Bench, -85., 0., -5., {EAct::BenchFlask, EAct::BenchBack, EAct::BenchFlask}},
		{1777, TEXT("trader"), EKind::Bench, 85., 0., 5., {EAct::BenchRoll, EAct::BenchLean, EAct::BenchBack}},
		{1777, TEXT("colonist"), EKind::Table, 250., 0., -35., {EAct::TableTalk, EAct::TablePad, EAct::TableTalk}},
	};

	// (-DailyMore: the rest of the range, on the same stages.)
	bool Shows(const FCast& Cast, const int32 Id)
	{
		static const bool bMore = FParse::Param(FCommandLine::Get(), TEXT("DailyMore"));
		const bool bOther = bMore && (Id == 775 || Id == 776 || Id == 777);
		return Cast.Stage == Id+(bOther ? 1000 : 0);
	}

	// Each stage is two shots of two or three people: the first company, then the second.
	int32 ShotOf(const FCast& Cast) { return Cast.Along > 30. ? 1 : 0; }
	// The two companies stand well apart, so that nobody of the one looks into the other's picture.
	double AlongOf(const FCast& Cast) { return Cast.Along+(ShotOf(Cast) ? 40. : -40.); }

	constexpr double WalkFrom = 640.;
	constexpr double SeatHip = 55., TableTop = 74., BarTop = 106., StaffTop = 94.;
	const FLinearColor Frame(.05f,.06f,.07f), Plate(.20f,.22f,.24f);
}

void FSpaceDailyTake::Begin(const int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front)
{
	End();
	*this = {};
	SpaceDailySets::Aloft(true);
	LastShot = 0;
	Stage = Id;
	FSpaceTownsfolk::bStageStands = true;
	const FVector Up = Site.GetActorUpVector();
	Base = FTransform(FRotationMatrix::MakeFromXZ(Front, Up).ToQuat(), Floor);
	Csv = TEXT("time,who,act,weight,step_x,short_l,short_r,bent_l,bent_r,lx,ly,lz,rx,ry,rz,item_l,item_r,clip\n");
	UWorld* World = Site.GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AActor* Stand = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	USceneComponent* Root = NewObject<USceneComponent>(Stand);
	Root->SetMobility(EComponentMobility::Movable);
	Stand->SetRootComponent(Root);
	Root->RegisterComponent();
	Root->SetWorldTransform(Base);
	Set = Stand;
	if (OnStairs()) { BeginStairs(Site); return; }
	for (int32 I = 0; I < UE_ARRAY_COUNT(Casts); ++I)
	{
		const FCast& Cast = Casts[I];
		if (!Shows(Cast, Id)) { continue; }
		const FVector At = Base.TransformPosition(FVector(Cast.Near-(Cast.Kind == EKind::Walk ? WalkFrom : 0.), AlongOf(Cast), 0.));
		const FVector Face = Base.TransformVectorNoScale(FVector::ForwardVector.RotateAngleAxis(Cast.Turn, FVector::UpVector));
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), At, Face.Rotation(), Params);
		if (!Person) { continue; }
		Person->SetActorTickEnabled(false);
		Person->Site = &Site;
		const uint32 Seed = 4211u+static_cast<uint32>(Id)*37u+static_cast<uint32>(I)*(Id == 832 || Id == 837 ? 977u : 613u);
		Person->Stand(Cast.Role, Seed, At, Face, Up, Site.PlaceIndex(), true, Seed);
		Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
		if (AGameModeBase* Director = World->GetAuthGameMode()) { Person->BodyMesh()->AddTickPrerequisiteActor(Director); }
		Person->SetNearFaceSlotIndex(Company.Num());
		Person->ReadyForCloseup(true);
		FPlayer& Player = Company.AddDefaulted_GetRef();
		Player.Who = Person; Player.Cast = I;
	}
}

void FSpaceDailyTake::End()
{
	for (FPlayer& Player : Company) { if (ASpaceNpc* Person = Player.Who.Get()) { Person->Destroy(); } }
	Company.Reset();
	if (AActor* Stand = Set.Get()) { Stand->Destroy(); }
	FSpaceTownsfolk::bStageStands = false;
}

void FSpaceDailyTake::Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt, const double Duration)
{
	if (OnStairs()) { StepStairs(Site, Walker, Camera, Time, Dt, Duration); return; }
	const FVector Up = Base.GetUnitAxis(EAxis::Z), Front = Base.GetUnitAxis(EAxis::X);
	const double Half = FMath::Max(Duration, 1.)*.5;
	const int32 Shot = Time < Half ? 0 : 1;
	const bool bCut = Shot != LastShot && Time > 0.;
	LastShot = Shot;
	const double Turn = FMath::Fmod(Time, Half)/Half;
	double Least = -WalkFrom;
	static const bool bTurnFeet = FParse::Param(FCommandLine::Get(), TEXT("TurnFeet"));
	for (FPlayer& Player : Company)
	{
		ASpaceNpc* Person = Player.Who.Get();
		if (!Person) { continue; }
		const FCast& Cast = Casts[Player.Cast];
		Person->NearCm = 320.;
		const FVector Face = Base.TransformVectorNoScale(FVector::ForwardVector.RotateAngleAxis(Cast.Turn, FVector::UpVector));
		if (!Player.bPlaced)
		{
			FVector Ground;
			if (!Person->FloorUnder(Person->FloorAt, Ground)) { continue; }
			Person->Place(Ground, Face);
			Player.bPlaced = true;
			const FVector Right = Up^Face;
			TArray<EAct> Acts;
			for (const EAct Act : Cast.Acts) { if (Act != EAct::None) { Acts.Add(Act); } }
			TOptional<FTransform> Work;
			const auto Job = [&](const double Ahead, const double High) { Work = FTransform(FRotationMatrix::MakeFromXZ(Face, Up).ToQuat(), Ground+Face*Ahead+Up*High); };
			const auto Box = [&](const FVector& Middle, const FVector& Size, const FLinearColor& Color)
			{
				USceneComponent* Part = SpaceBuild::AddShape(Set.Get(), Set->GetRootComponent(), TEXT("Cube"), Size, FVector::ZeroVector, FRotator::ZeroRotator, Color, .2f, .5f, FLinearColor::Black);
				Part->SetWorldLocationAndRotation(Ground+Face*Middle.X+Right*Middle.Y+Up*Middle.Z, FRotationMatrix::MakeFromXZ(Face, Up).ToQuat());
				return ::Cast<UPrimitiveComponent>(Part);
			};
			// (What they are to find for themselves has to be there for a trace.)
			// (An unseen cube did not stop a ray through the world, only one cast at it alone: two people stood before a wall for minutes and found nothing to lean on.)
			const auto Solid = [&](const FVector& Middle, const FVector& Size)
			{
				UBoxComponent* Part = NewObject<UBoxComponent>(Set.Get());
				Part->SetMobility(EComponentMobility::Movable);
				Part->SetBoxExtent(Size*.5, false);
				Part->SetCollisionProfileName(TEXT("BlockAll"));
				Part->SetWorldLocationAndRotation(Ground+Face*Middle.X+Right*Middle.Y+Up*Middle.Z, FRotationMatrix::MakeFromXZ(Face, Up).ToQuat());
				Part->RegisterComponent();
				Part->AttachToComponent(Set->GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform);
				Player.Solid = Part;
			};
			USceneComponent* Root = Set->GetRootComponent();
			const auto Foot = [&](const double Ahead) { return FTransform(FRotationMatrix::MakeFromXZ(Face, Up).ToQuat(), Ground+Face*Ahead).GetRelativeTransform(Root->GetComponentTransform()); };
			switch (Cast.Kind)
			{
			case EKind::Table: case EKind::Bench:
			{
				FSpaceSmartObjectClaim& Claim = Person->ActiveSmartClaim;
				Claim.SlotKindMask = ESpaceSmartSlotKind::SitPlazaBench;
				Claim.bHasSeatHip = true;
				Claim.SeatHipWorldCm = Ground+Up*SeatHip;
				Claim.EntryStandWorldCm = Ground+Face*60.;
				Claim.FacingWorld = Face;
				Claim.SiteKey = TEXT("daily_take"); Claim.PartId = TEXT("daily_take_seat");
				Claim.ClaimHandle = Claim.SlotId = 0x40000000+Player.Cast; // (no slot of the place: letting go of it does nothing)
				Person->bHasSmartClaim = Person->bArrivedAtSmartSlot = true;
				Person->Sitting = 1.;
				SpaceDailySets::Stool(*Set, Root, Foot(-4.), 46.);
				if (Cast.Kind == EKind::Table)
				{
					SpaceDailySets::Table(*Set, Root, Foot(59.), 70., 84., TableTop);
					Solid({59., 0., TableTop*.5}, {9., 9., TableTop-8.}); Solid({59., 0., TableTop-3.}, {66., 80., 4.}); // (a board on a column: the legs go under it)
					Job(38., TableTop);
				}
				break;
			}
			case EKind::Counter: SpaceDailySets::Counter(*Set, Root, Foot(52.), 60., 115.4, BarTop); Solid({53., 0., BarTop*.5}, {54., 114., BarTop-2.}); Job(36., BarTop); break;
			case EKind::Staff: SpaceDailySets::Counter(*Set, Root, Foot(52.), 60., 138., StaffTop); Solid({53., 0., StaffTop*.5}, {54., 136., StaffTop-2.}); Job(36., StaffTop); break;
			case EKind::Panel:
				if (Cast.Peer >= 0 && !FParse::Param(FCommandLine::Get(), TEXT("PriorTradeSets"))) { SpaceDailySets::Trade(*Set, Root, Foot(58.), 127., static_cast<SpaceDailySets::ETrade>(Cast.Peer)); }
				else { SpaceDailySets::Panel(*Set, Root, Foot(58.), 14., 92., 224., 127.); }
				Job(50., 127.); break;
			case EKind::Wall: Solid({-150., 0., 118.}, {14., 150., 236.}); SpaceDailySets::Panel(*Set, Root, FTransform(FRotator(0., 180., 0.))*Foot(-150.), 14., 150., 236., 198.); break;
			case EKind::Rail: Solid({126., 0., 50.}, {4., 128., 92.}); Solid({126., 0., 101.}, {8., 134., 6.}); SpaceDailySets::Rail(*Set, Root, Foot(126.), 134., 104.); break;
			case EKind::Edge: Solid({-160., 0., Cast.High*.5}, {74., 104., Cast.High}); SpaceDailySets::Under(*Set, Root, Foot(-160.), 74., 104., Cast.High, static_cast<uint32>(Player.Cast)); break;
			case EKind::Floor: if (Stage != 837) { SpaceDailySets::Unit(*Set, Root, FTransform(FVector(0., 13., 0.))*Foot(42.), 28., 40., 10., static_cast<uint32>(Player.Cast)); } Job(42., 10.); Person->bBentToWork = true; Person->Crouch = 1.; break;
			case EKind::Stand: break;
			default: break;
			}
			if (!Acts.IsEmpty()) { FSpaceDailyLife::Script(*Person, Acts, Half/Acts.Num()-(SpaceDaily::ActOf(Acts[0]).R == SpaceDaily::EItem::Gun ? 0. : 1.3), Work); }
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		if (!Person->HasAppearance()) { continue; }
		double Speed = 0.;
		FVector Look = Face;
		bool bArmed = false;
		if (Cast.Kind == EKind::Walk && Time > 0.)
		{
			// (Back to where they set out from at the cut, so nobody leaves the paving.)
			if (bCut) { Person->Place(Base.TransformPosition(FVector(Cast.Near-WalkFrom, AlongOf(Cast), 0.))+Up*FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Up), Front); Player.Hand[0] = Player.Hand[1] = FVector::ZeroVector; }
			// (-TurnFeet: they stop, each at another point of the stride, turn to something and stand, and walk on. For measuring the feet.)
			const double Round = FMath::Fmod(Time+.23*Player.Cast, 5.3), Stood = Round-1.9;
			const bool bStops = bTurnFeet && Stood > 0.;
			const FVector Was = Person->FloorAt;
			if (!bStops) { Person->Advance(Front, 128., Dt); }
			Speed = FVector::VectorPlaneProject(Person->FloorAt-Was, Up).Size()/FMath::Max(Dt, 1.e-3);
			Look = Front;
			if (bStops)
			{
				static const double Angles[] = {60., -90., 135., -180., 90., -45.};
				Look = FQuat(Up, FMath::DegreesToRadians(Angles[(Player.Cast+FMath::FloorToInt32((Time+.23*Player.Cast)/5.3))%6])).RotateVector(Front);
				bArmed = SpaceDaily::ActOf(Cast.Acts[0]).R == SpaceDaily::EItem::Gun;
			}
			if (bTurnFeet)
			{
				const auto At = [&](const TCHAR* Bone) { return Base.InverseTransformPosition(Person->BodyMesh()->GetSocketLocation(Bone)); };
				const FVector L = At(TEXT("ball_l")), R = At(TEXT("ball_r")), Floor = Base.InverseTransformPosition(Person->FloorAt), Way = Base.InverseTransformVectorNoScale(Person->Facing);
				Feet += FString::Printf(TEXT("%.3f,%d,%d,%.3f,%.1f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f\n"), Time, Player.Cast, bArmed, bStops ? Stood : -1.,
					FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X)), L.X, L.Y, L.Z-Floor.Z, R.X, R.Y, R.Z-Floor.Z, Floor.X, Floor.Y);
			}
		}
		if (Cast.Kind == EKind::Alert)
		{
			// Alarmed for a while, one a moment after another, and then stood down again.
			const double From = Half*.26+.3*(Player.Cast%2), Now = FMath::Fmod(Time, Half);
			bArmed = Now > From && Now < From+Half*.26;
			if (bArmed) { Look = Base.TransformPosition(FVector(900., 160., 130.))-Person->GetActorLocation(); }
		}
		const double Into = Time-(ShotOf(Cast) ? Half : 0.);
		if (Cast.Kind == EKind::Wall || Cast.Kind == EKind::Rail || Cast.Kind == EKind::Edge)
		{
			// Sent there one after another; everything from then on is what anybody in a street would do.
			if (!Player.bSent && Person->Daily && Into > .4+.5*(Player.Cast%3))
			{
				// (Whatever they have in their hands is put away first.)
				const bool bFree = Person->Daily->FreeHands();
				if (!bFree) { Person->Daily->Enough(0.); }
				Player.bSent = bFree && FSpaceDailyStreet::Rest(*Person, Cast.Kind == EKind::Rail ? Face : -Face, Half-3.-Into-6.5, Cast.Peer == 1);
				Rested += Player.bSent;
				if (UPrimitiveComponent* Part = Player.Solid.Get(); !Player.bSent && Into > 7. && Part)
				{
					// (Is it there, does it take part, and does it alone stop a ray?)
					const FVector From = Person->FloorAt+Up*82.;
					FHitResult Hit;
					FCollisionQueryParams Query(SCENE_QUERY_STAT(DailySolid), true);
					FCollisionQueryParams Plain(SCENE_QUERY_STAT(DailySolid), false);
					const FVector At = Person->GetActorTransform().InverseTransformVectorNoScale(Part->GetComponentLocation()-Person->FloorAt), Middle = Part->GetComponentLocation();
					const bool bFine = Part->LineTraceComponent(Hit, From, From+(Middle-From)*1.5, Query), bPlain = Part->LineTraceComponent(Hit, From, From+(Middle-From)*1.5, Plain);
					const FVector Size = Part->Bounds.BoxExtent;
					Worst += FString::Printf(TEXT(" [solid at %.0f %.0f %.0f, half %.0f %.0f %.0f, collision %d, actor %d, state %d, hit fine %d plain %d]"), At.X, At.Y, At.Z, Size.X, Size.Y, Size.Z,
						static_cast<int32>(Part->GetCollisionEnabled()), Part->GetOwner() ? Part->GetOwner()->GetActorEnableCollision() : 0, Part->IsPhysicsStateCreated(), bFine, bPlain);
				}
				if (!Player.bSent && Into > 7.) { Player.bSent = true; Worst += FString::Printf(TEXT(" %d:%s%s"), Player.Cast, bFree ? FSpaceDailyStreet::Why : TEXT("hands never free"), *FSpaceDailyStreet::Felt); }
			}
			if (Player.bSent) { FSpaceDailyStreet::Tick(*Person, Dt, false, Speed, Look); }
		}
		if (Cast.Kind == EKind::Ring && Person->Daily)
		{
			int32 First = 0;
			while (Casts[First].Stage != Stage || Casts[First].Kind != EKind::Ring) { ++First; }
			const auto Of = [&](const int32 I) { const FPlayer* One = Company.FindByPredicate([&](const FPlayer& P) { return P.Cast == First+I; }); return One ? One->Who.Get() : nullptr; };
			const int32 Me = Player.Cast-First;
			// (-TalkAlone: only two, so that they have time for one of the captured talks.)
			static const bool bAlone = FParse::Param(FCommandLine::Get(), TEXT("TalkAlone"));
			if (bAlone && !Player.bSent) { Person->Daily->bPlain = true; } // (with nothing in their hands)
			if (!Player.bSent && Into > (Me == 2 ? bAlone ? 1.e6 : 2.6 : .1) && Of(0) && Of(1) && Of(0)->HasAppearance() && Of(1)->HasAppearance())
			{
				Player.bSent = Me == 1 || (Me == 0 ? FSpaceDailyStreet::Gather(*Of(0), *Of(1), Half-1.) : FSpaceDailyStreet::JoinIn(*Person, *Of(0), 5.));
				if (Me == 2 && Player.bSent) { ++Rested; }
			}
			const bool bWith = Player.bSent && FSpaceDailyStreet::Tick(*Person, Dt, false, Speed, Look);
			Player.bMet |= bWith && Me == 2;
			if (Player.bMet && !bWith)
			{
				// On their way again.
				Player.Went = FMath::FInterpTo(Player.Went, 118., Dt, 2.6);
				const FVector Way = Base.TransformVectorNoScale(FVector(.45, .9, 0.)).GetSafeNormal();
				if (Person->Advance(Way, Player.Went, Dt)) { Speed = Player.Went; Person->MoveDir = Way; }
				Look = Way;
			}
		}
		if (Stage == 836 && Cast.Kind == EKind::Live && Person->Daily)
		{
			// Asked the way: down the street on their right.
			if (Player.bSent || Into > 1.2) { if (!Player.bSent) { Player.bSent = Person->Daily->FreeHands(); if (Player.bSent) { Person->Daily->ShowWayTo(Base.TransformPosition(FVector(500., -2600., 160.))); } } }
			else { Person->Daily->Still = .5; }
		}
		if (Stage == 839 && Person->Daily && Shot == ShotOf(Cast))
		{
			// Two seconds with empty hands, then it is out; in the second company it is pointed at the first of them for a while.
			const bool bPoint = Shot == 1 && Into > 2. && Into < 7.;
			const FVector Lens = Base.TransformPosition(FVector(300., Shot ? 165. : -165., 150.));
			FVector At = Lens-Front*300.;
			for (const FPlayer& One : Company) { if (One.Who.IsValid() && Casts[One.Cast].Kind == EKind::Live && ShotOf(Casts[One.Cast]) == Shot) { At = One.Who->GetActorLocation()+Up*20.; break; } }
			FSpaceDailyStreet::Watcher = FSpaceDailyStreet::FWatcher{Lens, (At-Lens).GetSafeNormal(), Into < 2. ? 0 : bPoint ? 2 : Into < 10. ? 1 : 0};
			FSpaceDailyStreet::Notice(*Person, &Walker, Dt, Cast.Kind == EKind::Live, Speed, Look);
			FSpaceDailyStreet::Watcher.Reset();
			if (Person->Daily->Wary > 0.) { Eyed |= 1 << (Player.Cast%4); }
			Gave = FMath::Max(Gave, FMath::RoundToInt32(Person->Daily->Backed));
		}
		if (Cast.Kind == EKind::Back)
		{
			// (As in SpaceDailyNotice.cpp, from a lens that points a weapon.)
			const double Pace = Into > 1.2 && Player.Went < 300. ? 62.*FMath::SmoothStep(1.2, 1.7, Into)*(1.-.6*FMath::SmoothStep(210., 300., Player.Went)) : 0.;
			if (Pace > 0. && Person->Advance(-Face, Pace, Dt)) { Speed = Pace; Player.Went += Pace*Dt; Person->MoveDir = -Face; }
		}
		if (Cast.Kind == EKind::Pair)
		{
			const int32 Which = Cast.Peer/2;
			const FPlayer& Other = Company[Cast.Peer];
			if (Other.Who.IsValid()) { Look = FVector::VectorPlaneProject(Other.Who->FloorAt-Person->FloorAt, Up); }
			if (Person->Daily) { Person->Daily->Join(true, FMath::FloorToInt32(Time/2.6)%2 == Cast.Peer%2, false); if (Into < 1.5) { Person->Daily->Still = .5; } }
			FSpaceDailyStreet::FPair& Pair = Pairs[Which];
			if (Cast.Peer%2 && Into > 0. && Time > 0. && Other.Who.IsValid() && Other.Who->Daily && Person->Daily)
			{
				using EDeed = FSpaceDailyStreet::EDeed;
				static const EDeed List[2][3] = {{EDeed::Clasp, EDeed::Give, EDeed::None}, {EDeed::Laugh, EDeed::Show, EDeed::None}};
				Pair.A = Person; Pair.B = Other.Who; Pair.bMet = true;
				if (Pair.Deed == EDeed::None)
				{
					Pair.Next = 1.e6;
					if ((PairWait[Which] -= Dt) <= 0. && List[Which][PairStep[Which]] != EDeed::None && FSpaceDailyStreet::Begin(Pair, List[Which][PairStep[Which]])) { ++PairStep[Which]; ++Deeds; PairWait[Which] = 1.2; }
				}
				if (Pair.Deed != EDeed::None) { FSpaceDailyStreet::Deeds(Pair, Dt); }
			}
		}
		if (Cast.Kind == EKind::Talk)
		{
			int32 First = 0;
			while (Casts[First].Stage != Stage) { ++First; }
			if (Company.IsValidIndex(Cast.Peer) && Company[Cast.Peer].Who.IsValid())
			{
				Person->ChatWith = Company[Cast.Peer].Who.Get();
				Look = Company[Cast.Peer].Who->GetActorLocation()-Person->GetActorLocation();
			}
			if (USpaceAnimInstance* Pose = ::Cast<USpaceAnimInstance>(Person->BodyMesh()->GetAnimInstance()))
			{
				const int32 Me = Player.Cast-First, Group = Me < 2 || Stage == 837 ? 2 : 3;
				Pose->Bridge.bIsSpeaking = FMath::FloorToInt32(Time/2.6)%Group == (Me < 2 ? Me : Me-2);
			}
		}
		Person->Present(Dt, Speed, Speed > 0. ? Person->MoveDir : FVector::ZeroVector, Look, bArmed);
		if (ShotOf(Cast) == Shot) { Least = FMath::Max(Least, FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Front)); }

		// Last frame's finished pose against what was asked of it.
		const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Person);
		if (Time <= 0. || !Life) { continue; }
		const SpaceDaily::FShown& Now = Life->Shown().Shown;
		Seen.Add(static_cast<uint8>(Now.Act));
		const FTransform Own(FRotationMatrix::MakeFromXZ(Person->Facing, Up).ToQuat(), Person->FloorAt);
		const TCHAR* Hands[] = {TEXT("hand_l"), TEXT("hand_r")};
		double At[2][3]; double Lift[2] = {999., 999.};
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FVector P = Own.InverseTransformPosition(Person->BodyMesh()->GetSocketLocation(Hands[Side]));
			At[Side][0] = P.X; At[Side][1] = P.Y; At[Side][2] = P.Z;
			const FVector Moved = P-Player.Hand[Side];
			// A jump: far in one frame, and not as they were already going.
			if (!Player.Hand[Side].IsZero() && (Moved-Player.Moved[Side]).Size() > 9. && !bArmed)
			{
				++Jumps;
				if (Worst.Len() < 160) { Worst += FString::Printf(TEXT(" %s%s@%.1f"), ANSI_TO_TCHAR(SpaceDaily::ActOf(Now.Act).Words), Side ? TEXT("R") : TEXT("L"), Time); }
			}
			Player.Moved[Side] = Player.Hand[Side].IsZero() ? FVector::ZeroVector : Moved;
			Player.Hand[Side] = P;
			if (const USceneComponent* Thing = Life->Thing(Side))
			{
				const FTransform Head = Person->BodyMesh()->GetSocketTransform(TEXT("head"));
				Lift[Side] = FVector::Dist(Thing->GetComponentLocation(), Head.GetLocation());
			}
			if (Now.Weight > .98)
			{
				const double Miss = Life->Shown().Short[Side];
				Short += Miss; ++Held;
				if (Miss > WorstShort) { WorstShort = Miss; }
				WorstBend = FMath::Max(WorstBend, static_cast<double>(Life->Shown().Bent[Side]));
			}
		}
		++Rows;
		const USpaceAnimInstance* Moves = ::Cast<USpaceAnimInstance>(Person->BodyMesh()->GetAnimInstance());
		const FString Clip = Moves ? Moves->BpMotionMatchedClipName.ToString() : FString(TEXT("-"));
		Csv += FString::Printf(TEXT("%.3f,%d,%d,%.3f,%.1f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.1f,%.1f,%s\n"), Time, Player.Cast, static_cast<int32>(Now.Act), Now.Weight,
			static_cast<double>(Life->Plan().StepIndex()), Life->Shown().Short[0], Life->Shown().Short[1], Life->Shown().Bent[0], Life->Shown().Bent[1],
			At[0][0], At[0][1], At[0][2], At[1][0], At[1][1], At[1][2], Lift[0], Lift[1], *Clip);
	}
	Walked = Least;
	double From = 1.e6, To = -1.e6;
	for (const FCast& Cast : Casts) { if (Shows(Cast, Stage) && ShotOf(Cast) == Shot) { From = FMath::Min(From, AlongOf(Cast)); To = FMath::Max(To, AlongOf(Cast)); } }
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, Along=Walked, Turn, Middle=.5*(From+To), Wide=To-From, Id=Stage](ACameraActor& Lens, ASpaceCharacter&)
	{
		// At the height of their eyes, near enough for hands and faces, and drifting a little.
		const bool bWalk = Id == 773 || Id == 775 || (Id == 838 && Middle < 0.), bLow = Id == 781 || (Id == 837 && Middle < 0.), bSeated = Id == 777;
		const double Off = (Id == 780 || Id == 831 ? -70. : 0.)+FMath::Lerp(38., -38., FMath::SmoothStep(.05, .95, Turn));
		// (Whole people where it is about what they lean on or sit on; nearer where it is about a nod.)
		const double Back = (bLow || bSeated ? 262. : Id == 834 ? 345. : Id == 836 && Middle < 0. ? 236. : 292.)+FMath::Max(0., Wide-130.)*.42;
		const FVector Pivot(bWalk ? Along-30. : 0., Middle, bLow ? 62. : bSeated || Id == 834 ? 84. : Id == 836 && Middle < 0. ? 116. : 98.), Eye(Pivot.X+Back, Middle+Off, bLow ? 112. : bSeated ? 134. : 152.);
		const FVector At = Frame.TransformPosition(Eye);
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Frame.TransformPosition(Pivot)-At, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(64.f);
	});
}

bool FSpaceDailyTake::Finish(const FString& ShotDir, FString& Note)
{
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("daily_%d.csv"), Stage)));
	if (OnStairs()) { return FinishStairs(Note); }
	if (!Feet.IsEmpty()) { FFileHelper::SaveStringToFile(TEXT("time,cast,armed,stood,yaw,lx,ly,lz,rx,ry,rz,fx,fy\n")+Feet, *(ShotDir / FString::Printf(TEXT("turnfeet_%d.csv"), Stage))); }
	TSet<uint8> Wanted;
	for (const FCast& Cast : Casts) { if (Shows(Cast, Stage)) { for (const EAct Act : Cast.Acts) { if (Act != EAct::None) { Wanted.Add(static_cast<uint8>(Act)); } } } }
	const int32 Missing = Wanted.Difference(Seen).Num();
	const double Mean = Held ? Short/Held : 99.;
	Note = FString::Printf(TEXT("people=%d rows=%d rests=%d deeds=%d eyed=%d backed=%dcm acts=%d/%d short=%.2f/%.1fcm bend=%.2f jumps=%d%s"), Company.Num(), Rows, Rested, Deeds, FMath::CountBits(static_cast<uint64>(Eyed)), Gave, Wanted.Num()-Missing, Wanted.Num(), Mean, WorstShort, WorstBend, Jumps, *Worst);
	const int32 Aloft = SpaceDailySets::Aloft();
	Note += FString::Printf(TEXT(" in_the_air=%d"), Aloft);
	const bool bPass = Aloft == 0 && Rows > 200 && Missing == 0 && Mean < 1.5 && WorstShort < 12. && Jumps == 0 && (Stage != 834 || Rested == 5) && (Stage != 835 || Deeds == 4) && (Stage != 839 || (Eyed && Gave > 200));
	return bPass; // (They stay for the closing still: End() comes after it.)
}
