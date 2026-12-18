#include "SpaceTernHouse.h"
#include "SpaceGuestStair.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"

namespace TernUse
{
	static FVector SiteM(const ASpaceSite& Site, FVector WorldCm)
	{
		const FVector Local = Site.GetActorTransform().InverseTransformPositionNoScale(WorldCm);
		return FVector(Local.X,-Local.Y,Local.Z)*.01;
	}

	static FVector Feet(const ASpaceSite& Site, const ASpaceCharacter& By)
	{
		return SiteM(Site, By.GetActorLocation()) - FVector(0.,0.,By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*.01);
	}

	static const FSpaceGuestStay* Key(const ASpaceSite& Site)
	{
		const UWorld* World = Site.GetWorld();
		const auto* Game = World ? World->GetAuthGameMode<ASpaceGameMode>() : nullptr;
		return Game ? &Game->Guest() : nullptr;
	}

	static bool Active(const ASpaceSite& Site, const ASpaceCharacter& By)
	{
		return !Site.IsHidden() && !By.IsDown() && !By.IsRiding() && !By.IsSeatedInShip()
			&& !By.IsAboard() && !By.IsCarrying() && !By.IsInSmartObjectSlot();
	}
}

FVector FSpaceTernHouse::FBranch::InSite(FVector P) const
{
	return Anchor + P.RotateAngleAxis(Yaw,FVector::UpVector);
}

FVector FSpaceTernHouse::FBranch::FromSite(FVector P) const
{
	return (P-Anchor).RotateAngleAxis(-Yaw,FVector::UpVector);
}

const FSpaceTernHouse::FBranch* FSpaceTernHouse::Near(FVector LocationM) const
{
	for (const auto& Pair : Branches)
	{
		const FBranch& At = Pair.Value;
		if ((LocationM-At.Anchor).SizeSquared2D() > 15.*15.) { continue; }
		const FVector P = At.FromSite(LocationM);
		if (FMath::Abs(P.X) <= 9.98 && FMath::Abs(P.Y) <= 9.12 && P.Z > -.67 && P.Z < 15.71)
		{
			return &At;
		}
	}
	return nullptr;
}

bool FSpaceTernHouse::IsInteriorMesh(const FString& Object)
{
	// The walkable stair is entirely within a building. It must not inherit
	// the kilometre-scale visibility range of an outdoor stair or viaduct.
	if (!Object.Contains(TEXT("/TernHouse/"))) { return false; }
	for (const TCHAR* Street : {TEXT("th01_house"),TEXT("th01_pier"),TEXT("th01_belvedere"),
		TEXT("th01_tent"),TEXT("th01_vault"),TEXT("th01_pagoda"),TEXT("th01_fern"),
		TEXT("th01_sound"),TEXT("th01_claret")})
	{
		if (Object.Contains(Street)) { return false; }
	}
	return true;
}

void FSpaceTernHouse::Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Building,
	double LampScale, TArray<TWeakObjectPtr<USceneComponent>>& Components)
{
	const int32 Plot = FCString::Atoi(*Building.BuildingId.Mid(3));
	const FBranch* At = Find(Plot);
	if (!At || !Site.GetWorld()) { return; }
	// A light belongs to the room's actual fixture. Short throw prevents
	// a kitchen bulb leaking across the block or into a bedroom above it.
	for (const FLamp& Fitting : Fixtures)
	{
		auto* Light = NewObject<UPointLightComponent>(&Site);
		Light->SetupAttachment(Site.GetRootComponent());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(ASpaceSite::SiteLocalCm(At->InSite(Fitting.Position), true));
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(static_cast<float>(Fitting.Lumens * LampScale));
		Light->SetLightColor(Fitting.Tint);
		Light->SetAttenuationRadius(Fitting.Radius*100.f);
		Light->SetSourceRadius(Fitting.Source*100.f);
		Light->SetCastShadows(false);
		Light->SetAffectTranslucentLighting(false);
		Light->SetVolumetricScatteringIntensity(0.f);
		const auto& P = Fitting.Position;
		const bool bSuite = P.Y<0. && P.Z>4.08 && P.Z<12.24;
		Light->MaxDrawDistance = bSuite ? 1450.f : 2210.f;
		Light->MaxDistanceFadeRange = bSuite ? 460.f : 620.f;
		Light->RegisterComponent();
		Components.Add(Light);
	}
	auto Display = [&](EDisplay Kind, int32 Room, FVector Offset, double Angle, const TCHAR* Path)
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr,Path);
		if (!Mesh) { return; }
		auto* Object = NewObject<UStaticMeshComponent>(&Site);
		Object->SetupAttachment(Site.GetRootComponent());
		Object->SetMobility(EComponentMobility::Movable);
		Object->SetStaticMesh(Mesh);
		Object->SetRelativeTransform(ASpaceSite::InstanceLocalTransform(At->InSite(Offset), At->Yaw+Angle,
			0.,0.,FVector::OneVector,true));
		Object->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Object->SetCanEverAffectNavigation(false);
		Object->SetCastShadow(false);
		Object->SetCullDistance(2350.f);
		Object->SetVisibility(false);
		Object->RegisterComponent();
		Components.Add(Object);
		Displays.Add(FDisplay{Plot,Room,Kind,Object});
	};
	constexpr const TCHAR* Plate = TEXT("/Game/Art/Modular/TernHouse/SM_th01_plate.SM_th01_plate");
	Display(EDisplay::Plate,201,{-4.419,-8.031,5.228},180.,Plate);
	Display(EDisplay::Plate,302,{4.419,-8.031,9.308},180.,Plate);
	Display(EDisplay::Print,0,{.337,7.901,10.476},0.,TEXT("/Game/Art/Modular/TernHouse/SM_th01_photo.SM_th01_photo"));
	// Reuse the same physical plates in the folio rail. Only the two
	// guest rooms have readers, and only one can hold the player's key.
	// Each fitted branch shares a set, placed when the key changes.
	for (int32 I=0; I<4; ++I) { Display(EDisplay::Stamp,I,{},0.,Plate); }
	Display(EDisplay::Prize,0,{},0.,TEXT("/Game/Art/Modular/TernHouse/SM_th01_photo.SM_th01_photo"));
	constexpr const TCHAR* Hands = TEXT("/Game/Art/Modular/TernHouse/SM_th01_clock.SM_th01_clock");
	Display(EDisplay::Hour,0,{0.,.726,2.336},0.,Hands);
	Display(EDisplay::Minute,0,{0.,.69,2.336},0.,Hands);
	constexpr const TCHAR* Water = TEXT("/Game/Art/Modular/TernHouse/SM_th01_water.SM_th01_water");
	Display(EDisplay::Water,201,{-7.311,.813,5.258},0.,Water);
	Display(EDisplay::Water,302,{7.311,.813,9.338},0.,Water);
	VisibleRevision = ~0u;
	ClockMinute = -1;
}

int32 FSpaceTernHouse::DisplayedStamps(int32 Plot) const
{
	int32 Count = 0;
	for (const FDisplay& Entry : Displays)
	{
		if (Entry.Plot==Plot && Entry.Kind==EDisplay::Stamp && Entry.Item.IsValid()
			&& Entry.Item->IsRegistered() && Entry.Item->IsVisible() && Entry.Item->GetStaticMesh())
		{
			++Count;
		}
	}
	return Count;
}

void FSpaceTernHouse::Assign(FDoor& Door) const
{
	if (const FRoom* Room = Owners.Find(Door.DoorId))
	{
		Door.GuestPlot = Room->Plot;
		Door.GuestRoom = Room->Number;
		Door.bLocked = true;
	}
}

void FSpaceTernHouse::Tick(ASpaceSite& Site, TArray<FDoor>& Doors)
{
	if (Displays.IsEmpty() && Doors.IsEmpty()) { return; }
	const auto* Game = Site.GetWorld() ? Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	if (!Game) { return; }
	const FSpaceGuestStay& Stay = Game->Guest();
	Displays.RemoveAllSwap([](const FDisplay& Entry) { return !Entry.Item.IsValid(); });
	const int32 Minutes = FMath::FloorToInt(Site.GetSiteTimeOfDayHours()*60.);
	const auto& Pause = Game->RoomUse();
	const bool bTap = Pause.Action()==FSpaceGuestPause::EAction::Wash;
	const bool bChanged = VisibleRevision!=Stay.Revision() || bTap!=bWaterRunning;
	if (bChanged || ClockMinute != Minutes || bTap)
	{
		for (const FDisplay& Entry : Displays)
		{
			if (Entry.Kind==EDisplay::Hour || Entry.Kind==EDisplay::Minute)
			{
				if (ClockMinute == Minutes) { continue; }
				const FBranch* At = Find(Entry.Plot);
				if (!At) { continue; }
				const bool bHour = Entry.Kind==EDisplay::Hour;
				const double Degrees = bHour ? .5*(Minutes%720) : 6.*(Minutes%60);
				const FQuat Point(FVector::RightVector,FMath::DegreesToRadians(Degrees));
				Entry.Item->SetRelativeRotation(FRotator(0.,-At->Yaw,0.).Quaternion()*Point);
				Entry.Item->SetRelativeScale3D(bHour ? FVector(1.14,1.,.694) : FVector(.738,1.,1.));
				Entry.Item->SetVisibility(true);
			}
			else if (Entry.Kind==EDisplay::Stamp || Entry.Kind==EDisplay::Prize)
			{
				if (!bChanged) { continue; }
				const bool bPrize = Entry.Kind==EDisplay::Prize;
				const auto* At = Find(Entry.Plot);
				const bool bCollect = At && Stay.Host()==Entry.Plot && (bPrize ? Stay.StampCount()==4 :
					Stay.Stamped(static_cast<FSpaceGuestStay::EStudy>(Entry.Room)));
				if (bCollect)
				{
					const double Base = (Stay.Room()/100-1)*4.08;
					const double X = Stay.Room()==201 ? -7.776 : 7.776;
					const FVector Position = bPrize ? FVector(X,-3.217,Base+2.121) :
						FVector(X+(Entry.Room-1.5)*.436,-3.164,Base+1.119);
					const FVector Scale = bPrize ? FVector(.891,.46,1.) : FVector(.791,.82,.617);
					FTransform Pose = ASpaceSite::InstanceLocalTransform(At->InSite(Position),At->Yaw,0.,0.,Scale,true);
					if (!bPrize)
					{
						Pose.SetRotation(Pose.GetRotation()*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-90.)));
					}
					Entry.Item->SetRelativeTransform(Pose);
				}
				Entry.Item->SetVisibility(bCollect);
			}
			else if (Entry.Kind==EDisplay::Water)
			{
				const bool bUsing = Pause.TapAt(Entry.Plot,Entry.Room);
				if (bChanged) { Entry.Item->SetVisibility(bUsing); }
				if (bUsing)
				{
					const double Shimmer = .94+.086*FMath::Sin(Pause.Remaining()*31.41);
					Entry.Item->SetRelativeScale3D({Shimmer,Shimmer,1.});
				}
			}
			else if (bChanged)
			{
				const bool bImage = Stay.Returned() ||
					(Stay.Host() == Entry.Plot && Stay.Plate() == FSpaceGuestStay::EPlate::Developed);
				const bool bNegative = Stay.Owns(Entry.Plot,Entry.Room) && Stay.Plate() == FSpaceGuestStay::EPlate::Looking;
				Entry.Item->SetVisibility(Entry.Room ? bNegative : bImage);
			}
		}
		ClockMinute = Minutes;
		bWaterRunning = bTap;
		VisibleRevision = Stay.Revision();
	}

	const ASpaceCharacter* By = Game->PlayerCharacter();
	const bool bHere = IsValid(By) && !By->IsAboard() && !By->IsRiding() && !Site.IsHidden();
	const FVector Pos = bHere ? TernUse::Feet(Site,*By) : FVector::ZeroVector;
	for (FDoor& Door : Doors)
	{
		if (!Door.GuestRoom) { continue; }
		const FBranch* At = Find(Door.GuestPlot);
		if (!At) { continue; }
		const FVector Local = At->FromSite(Pos);
		const bool bInside = bHere && FSpaceGuestStay::InsideSuite(Door.GuestRoom,Local.X,Local.Y,Local.Z);
		const FVector Delta = ASpaceSite::SiteLocalCm(Pos,true)-Door.OriginLocalCm;
		const bool bLevel = bHere && Delta.Z > -29. && Delta.Z < 275.;
		const bool bThreshold = bLevel && FMath::Abs(Delta.Dot(Door.NormalLocal)) < 78.
			&& FMath::Abs(Delta.Dot(Door.TangentLocal)) < Door.WidthCm*.5+51.;
		// The house releases an outside key only when its holder is on
		// this floor. Any stranded visitor can push out from inside.
		Door.bGuestExit = bInside || (Door.bGuestExit && bThreshold);
		const bool bHolder = bLevel && Stay.Owns(Door.GuestPlot,Door.GuestRoom)
			&& Delta.SizeSquared2D() < 375.*375.;
		const bool bLock = !(bHolder || Door.bGuestExit);
		if (!bLock && bThreshold)
		{
			Door.TargetAlpha = 1.f;
			Door.HoldOpenSec = 1.f;
		}
		if (Door.bLocked != bLock)
		{
			Door.bLocked = bLock;
			Door.bManualHoldOpen = false;
			Door.bAntiPinchTriggered = false;
			if (bLock)
			{
				Door.TargetAlpha = 0.f;
				Door.HoldOpenSec = 0.f;
			}
		}
	}
}

bool FSpaceTernHouse::Inside(const ASpaceSite& Site, const ASpaceCharacter& By, int32 Plot, int32 Room) const
{
	const FBranch* Here = Find(Plot);
	if (!Here || !TernUse::Active(Site,By)) { return false; }
	const FVector P = Here->FromSite(TernUse::Feet(Site,By));
	return FSpaceGuestStay::InsideSuite(Room,P.X,P.Y,P.Z);
}

int32 FSpaceTernHouse::AtDesk(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (!TernUse::Active(Site,By)) { return 0; }
	const FVector Position = TernUse::Feet(Site,By);
	const FBranch* Here = Near(Position);
	if (!Here) { return 0; }
	const FVector P = Here->FromSite(Position);
	return FMath::Abs(P.Z) < .41 && FMath::Abs(P.X) < 2.187 && P.Y < -1.21 && P.Y > -3.477
		? Here->Address : 0;
}

FSpaceTernHouse::EPost FSpaceTernHouse::Job(const ASpaceSite& Site, FVector PostWorldCm, int32* OutDesk) const
{
	if (OutDesk) { *OutDesk = 0; }
	const FVector Position = TernUse::SiteM(Site,PostWorldCm);
	if (const FBranch* Here = Near(Position))
	{
		const FVector Post = Here->FromSite(Position);
		auto At = [&](FVector P) { return (Post-P).SizeSquared() < .61*.61; };
		if (At({0.,.111,0.}))
		{
			if (OutDesk) { *OutDesk = Here->Address; }
			return EPost::Clerk;
		}
		if (At({-7.727,6.209,0.})) { return EPost::Kitchen; }
		if (At({-3.623,5.448,4.08})) { return EPost::Librarian; }
		if (At({-3.177,6.447,8.16})) { return EPost::Photographer; }
	}
	return EPost::Other;
}

FSpaceTernHouse::FMark FSpaceTernHouse::Target(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (!TernUse::Active(Site,By)) { return {}; }
	const FVector Position = TernUse::Feet(Site,By);
	const FBranch* Here = Near(Position);
	const FSpaceGuestStay* Stay = TernUse::Key(Site);
	if (!Here || !Stay) { return {}; }
	const int32 Plot = Here->Address;
	const FVector P = Here->FromSite(Position);
	const FVector Eye = By.InteractionHeadCm();
	const FVector Look = By.InteractionAim().GetSafeNormal();
	auto Facing = [&](FVector Aim, double Limit, double Cosine, double ObjectRadius = 27.)
	{
		const FVector End = Site.ToWorld(Here->InSite(Aim));
		const FVector To = End-Eye;
		if (To.SizeSquared() > Limit*Limit || Look.Dot(To) < Cosine*To.Size()) { return false; }
		FCollisionQueryParams Query(TEXT("GuestUse"), true, &By);
		FHitResult Impact;
		return !Site.GetWorld()->LineTraceSingleByChannel(Impact,Eye,End,ECC_Visibility,Query)
			|| (Impact.GetActor() == &Site && Impact.Distance + ObjectRadius >= To.Size());
	};
	// The low bell and key folio are an independent way to settle a
	// deposit if a shift has changed, even in a game without residents.
	if (AtDesk(Site,By)==Plot && (Facing({-.611,-.935,1.18},211.,.967) ||
		Facing({.678,-.889,1.107},211.,.967))) { return {Plot,ETask::Desk}; }
	if (Stay->Host() == Plot)
	{
		const int32 Room = Stay->Room();
		const double H = (Room/100-1)*4.08;
		const bool bWest = Room == 201;
		const bool bPrivate = FSpaceGuestStay::InsideSuite(Room,P.X,P.Y,P.Z);
		if (bPrivate)
		{
			const double Side = bWest ? -1. : 1.;
			if (FMath::Abs(P.X) < 3.11)
			{
				if (Facing({Side*1.791,-7.684,H+.336},219.,.949) || Facing({Side*1.791,-7.952,H+.625},216.,.937))
				{
					return {Plot,ETask::Luggage};
				}
				if (Facing({Side*.294,-1.414,H+1.536},218.,.946) || Facing({Side*1.614,-1.403,H+.862},233.,.888))
				{
					return {Plot,ETask::Room};
				}
			}
			if (FMath::Abs(P.X)>6.21 && Facing({Side*7.311,.654,H+.997},222.,.926)) { return {Plot,ETask::Basin}; }
			if (FMath::Abs(P.X)>5.61 && P.Y< -3.1 && Facing(StudyAim(Plot,Room),221.,.925,32.5))
			{
				return {Plot,ETask::Folio};
			}
		}
		if (Stay->Plate() == FSpaceGuestStay::EPlate::Looking
			&& bPrivate
			&& Facing({bWest ? -4.419 : 4.419,-8.031,H+1.159},214.,.923))
		{
			return {Plot,ETask::Case};
		}
		if (Stay->Plate() == FSpaceGuestStay::EPlate::Found && FMath::Abs(P.Z-8.16) < .42
			&& Facing({.337,7.632,9.358},239.,.89)) { return {Plot,ETask::Lab}; }
	}
	if (FMath::Abs(P.Z-8.16) < .42 && (Stay->Returned() || (Stay->Host()==Plot
		&& Stay->Plate()==FSpaceGuestStay::EPlate::Developed))
		&& Facing({.337,7.797,10.476},314.,.881)) { return {Plot,ETask::Album}; }
	if (FMath::Abs(P.Z-4.08)<.42 && Facing({-6.866,6.649,4.963},207.,.917)) { return {Plot,ETask::TideTables}; }
	if (FMath::Abs(P.Z-12.24)<.42 && Facing({-5.169,-5.963,13.898},204.,.926)) { return {Plot,ETask::Lookout}; }
	if (FMath::Abs(P.Z)<.42 && Facing({7.116,-5.993,1.416},222.,.909,44.)) { return {Plot,ETask::Orrery}; }
	return {};
}

FString FSpaceTernHouse::Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	switch (Target(Site,By).Task)
	{
	case ETask::Desk: return TEXT("Tern House    Room keys and deposits");
	case ETask::Luggage: return TEXT("Open private luggage chest");
	case ETask::Room: return TEXT("Room controls    Rest and departures");
	case ETask::Basin: return TEXT("Wash up");
	case ETask::Folio: return TEXT("Open the guest album    The four brass wings");
	case ETask::Case: return TEXT("Recover the plate    First Light");
	case ETask::Lab: return TEXT("Develop First Light");
	case ETask::Album: return TEXT("Examine the restored print");
	case ETask::TideTables: return TEXT("Read the tide book");
	case ETask::Lookout: return TEXT("Read the telescope log");
	case ETask::Orrery: return TEXT("Read the pilot's chart");
	default: return FString();
	}
}

bool FSpaceTernHouse::Request(ASpaceSite& Site, const ASpaceCharacter& By) const
{
	const FMark Use = Target(Site,By);
	auto* Game = Site.GetWorld() ? Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Use.Task != ETask::None && Game && Game->IsPlayerCharacter(&By) &&
		Game->VisitGuestHouse(Site, Use.Address, static_cast<int32>(Use.Task));
}


bool FSpaceTernHouse::Passage(const ASpaceSite& Site,FVector FootCm,bool bTreads) const
{
	const FVector At=TernUse::SiteM(Site,FootCm);
	const FBranch* Here=Near(At);
	if (!Here) { return false; }
	const FVector P=Here->FromSite(At);
	return bTreads ? TernStair::OnFlight(P.X,P.Y,P.Z) : TernStair::Passage(P.X,P.Y,P.Z);
}

bool FSpaceTernHouse::LeavePassage(const ASpaceSite& Site,FVector FootCm,TArray<FVector>& Path) const
{
	const FVector At=TernUse::SiteM(Site,FootCm);
	const FBranch* Here=Near(At);
	if (!Here) { return false; }
	const FVector P=Here->FromSite(At);
	const auto Steps=TernStair::Exit(P.X,P.Y,P.Z);
	if (!Steps.Used) { return false; }
	Path.Reset();
	for (int I=0; I<Steps.Used; ++I)
	{
		const auto& Step=Steps.Via[I];
		Path.Add(Site.ToWorld(Here->InSite(FVector(Step.X,Step.Y,Step.Z))));
	}
	return true;
}

bool FSpaceTernHouse::AllowsPause(const ASpaceSite& Site,FVector FromCm,FVector AtCm) const
{
	const FVector At=TernUse::SiteM(Site,AtCm);
	const FBranch* Here=Near(At);
	const FVector From=TernUse::SiteM(Site,FromCm);
	const FBranch* Where=Near(From);
	if (!Here && !Where) { return true; }
	if (Here)
	{
		const auto P=Here->FromSite(At);
		// The private suites and stair are never casual destinations.
		if (TernStair::Passage(P.X,P.Y,P.Z) || (P.Y<1.34 && P.Z>3. && P.Z<11.)) { return false; }
	}
	// A nearby break, chair or chance chat is local to one floor. A
	// resident can still cross flights to go to work, home, or on a tour.
	return std::abs(At.Z-From.Z)<1.07;
}

FVector FSpaceTernHouse::GiveWay(const ASpaceSite& Site,FVector FootCm,FVector GapCm,FVector Direction,double Input,double Dt) const
{
	const FVector At=TernUse::SiteM(Site,FootCm);
	const FBranch* Here=Near(At);
	if (!Here) { return FVector::ZeroVector; }
	const FVector P=Here->FromSite(At);
	if (!TernStair::Passage(P.X,P.Y,P.Z)) { return FVector::ZeroVector; }
	const auto Across=Site.ToWorld(Here->InSite({1.,0.,0.}))-Site.ToWorld(Here->Anchor);
	if (std::abs(Direction.Dot(Across))>48.) { return FVector::ZeroVector; }
	return Across*TernStair::Sidestep(P.X,P.Y,Direction.Dot(GapCm)*.01,
		Site.GetActorUpVector().Dot(GapCm)*.01,Input,Dt);
}
