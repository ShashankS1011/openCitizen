#include "SpaceRainHouse.h"
#include "SpaceRainStair.h"
#include "SpaceVenueWarmup.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"

FVector FSpaceRainHouse::SitePoint(FVector HouseM)
{
	return FVector(54.447,208.934,17.69)+HouseM.RotateAngleAxis(14.,FVector::UpVector);
}

FVector FSpaceRainHouse::Local(const ASpaceSite& Site,FVector WorldCm)
{
	const FVector P=Site.GetActorTransform().InverseTransformPositionNoScale(WorldCm)*.01;
	return (FVector(P.X,-P.Y,P.Z)-FVector(54.447,208.934,17.69)).RotateAngleAxis(-14.,FVector::UpVector);
}

FVector FSpaceRainHouse::World(const ASpaceSite& Site,FVector HouseM)
{
	return Site.ToWorld(SitePoint(HouseM));
}

FVector FSpaceRainHouse::Post(Rain::EPost Role)
{
	using Rain::EPost;
	switch (Role)
	{
		case EPost::Weaver: return {2.639,17.201,.1};
		case EPost::Potter: return {3.573,16.574,-3.325};
		case EPost::Server: return {1.832,3.185,3.7};
		case EPost::Clerk: return {2.313,-.569,.004};
		default: return {0.,0.,-1.e6};
	}
}

Rain::EPost FSpaceRainHouse::Worker(const ASpaceNpc& Person,bool bAtDesk) const
{
	using Rain::EPost;
	const ASpaceSite* Site=Person.BelongsTo();
	if (!Site || Site->RainHouse()!=this) { return EPost::Other; }
	const FVector Job=Person.WorkPost();
	if (bAtDesk && (!Person.CanConverse() || FVector::DistSquared(Person.FloorPoint(),Job)>105.*105.))
	{
		return EPost::Other;
	}
	for (EPost Kind : {EPost::Clerk,EPost::Weaver,EPost::Potter,EPost::Server})
	{
		if (FVector::DistSquared(Job,World(*Site,Post(Kind)))<8.*8.) { return Kind; }
	}
	return EPost::Other;
}

ASpaceNpc* FSpaceRainHouse::Attendant(const ASpaceSite& Site,Rain::EPost Job) const
{
	if (Job==Rain::EPost::Other) { return nullptr; }
	const FVector Seat=World(Site,Post(Job));
	for (AActor* Member : Site.Folk())
	{
		auto* Person=Cast<ASpaceNpc>(Member);
		if (IsValid(Person) && !Person->IsDead() && FVector::DistSquared(Person->WorkPost(),Seat)<8.*8.
			&& Worker(*Person)==Job) { return Person; }
	}
	return nullptr;
}

void FSpaceRainHouse::Stream(ASpaceSite& Site,const FSpaceCityBuildingInterior& Unit,double LampScale,
	TArray<TWeakObjectPtr<USceneComponent>>& Components)
{
	if (!Fitted(Unit) || !Site.GetWorld()) { return; }
	const bool bOffice=Unit.BuildingId==TEXT("medina_gallery_03003");
	if (bOffice)
	{
		SpaceVenueWarmup::Entrance(TEXT("RainHouse"),{TEXT("rh01_register"),TEXT("rh01_desk"),TEXT("rh01_span")});
	}
	else
	{
		SpaceVenueWarmup::Entrance(TEXT("RainHouse"),{TEXT("rh01_stair"),TEXT("rh01_shop"),TEXT("rh01_loom")});
	}
	Live.RemoveAllSwap([](const FLiveLamp& Item){ return !Item.Lamp.IsValid(); });
	Displays.RemoveAllSwap([](const FDisplay& Item){ return !Item.Mesh.IsValid(); });
	// A short throw keeps light off the storey above. The gallery and
	// street-side lanterns can still be seen from either floor.
	for (const FLamp& Spot : Fixtures)
	{
		if (Spot.bExchange!=bOffice) { continue; }
		auto* Lamp=NewObject<UPointLightComponent>(&Site);
		Lamp->SetupAttachment(Site.GetRootComponent());
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocation(ASpaceSite::SiteLocalCm(Spot.SiteM,true));
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetIntensity(static_cast<float>(Spot.Lumens*LampScale));
		Lamp->SetLightColor(Spot.Colour);
		Lamp->SetAttenuationRadius(Spot.Radius*100.f);
		Lamp->SetSourceRadius(Spot.Source*100.f);
		Lamp->SetCastShadows(false);
		Lamp->SetAffectTranslucentLighting(false);
		Lamp->SetVolumetricScatteringIntensity(0.f);
		const double Z=Spot.SiteM.Z-17.69;
		const int32 Deck=Z>4. ? 2 : Z<-.58 ? -1 : 1;
		Lamp->MaxDrawDistance=bOffice || Deck==2 ? 2150.f : 1520.f;
		Lamp->MaxDistanceFadeRange=bOffice ? 540.f : 407.f;
		Lamp->RegisterComponent();
		Components.Add(Lamp);
		Live.Add({Lamp,Deck});
	}
	auto Fit=[&](EPart Part,const TCHAR* Id,int32 Outlet=INDEX_NONE)
	{
		const FString Path=FString::Printf(TEXT("/Game/Art/Modular/RainHouse/SM_rh01_%s.SM_rh01_%s"),Id,Id);
		UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
		if (!Mesh) { return; }
		auto* Piece=NewObject<UStaticMeshComponent>(&Site);
		Piece->SetupAttachment(Site.GetRootComponent());
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetStaticMesh(Mesh);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCanEverAffectNavigation(false);
		Piece->SetCastShadow(false);
		Piece->bAffectDistanceFieldLighting=false;
		Piece->SetCullDistance(2700.f);
		Piece->SetVisibility(false);
		Piece->RegisterComponent();
		Components.Add(Piece);
		Displays.Add({Part,Outlet,Piece});
	};
	if (bOffice)
	{
		Fit(EPart::Flag,TEXT("job"));
		Fit(EPart::Wheel,TEXT("urn"));
	}
	else
	{
		Fit(EPart::Shuttle,TEXT("boat"));
		Fit(EPart::Clock,TEXT("time"));
		Fit(EPart::Hand,TEXT("selector"));
		Fit(EPart::Jaw,TEXT("mark"));
		Fit(EPart::Stamp,TEXT("wax"));
		for (int32 I=0; I<3; ++I)
		{
			Fit(EPart::Cock,TEXT("valve"),I);
			Fit(EPart::Water,TEXT("level"),I);
			Fit(EPart::Stream,TEXT("jet"),I);
			Fit(EPart::Fall,TEXT("level"),I);
			Fit(EPart::Foam,TEXT("jet"),I);
		}
	}
	LastDisplay=LastLight=-1.;
}

void FSpaceRainHouse::Light(FVector Eye)
{
	static const bool bAll=FParse::Param(FCommandLine::Get(),TEXT("AllRainLights"));
	// The rear slabs close the gauge room and the clock hall. Keep the
	// full transition zone lit on the stairs, open galleries and street.
	const bool bInside=Eye.X>-3.08 && Eye.X<4.39 && Eye.Y>10.68 && Eye.Y<18.21;
	const bool bDrains=Eye.X>4.39 && Eye.X<12.36 && Eye.Y>10.66 && Eye.Y<13.93 && Eye.Z<-.26;
	const bool bBelow=!bAll && (bInside || bDrains) && Eye.Z<-.26;
	const bool bAbove=!bAll && bInside && Eye.Z>1.08;
	for (const auto& Entry : Live)
	{
		if (auto* Light=Entry.Lamp.Get())
		{
			const bool bDark=(bBelow && Entry.Group>0) || (bAbove && Entry.Group<0);
			if (Light->IsVisible()==bDark) { Light->SetVisibility(!bDark); }
		}
	}
}

Rain::Order FSpaceRainHouse::Quote(const ASpaceSite& Site) const
{
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	return Meter.Quote(Game ? Game->Books().Day() : 0,Site.GetSiteTimeOfDayHours());
}

void FSpaceRainHouse::Animate(const ASpaceSite& Site,double Clock)
{
	constexpr double X[]={7.,8.963,10.929};
	constexpr double Datum=-2.87;
	const Rain::Order Shown=Quote(Site);
	const double Hour=Site.GetSiteTimeOfDayHours();
	const double Delta=LastDisplay<0. ? 0. : FMath::Clamp(Clock-LastDisplay,0.,.21);
	const bool bLoom=Clock-ShuttleAt<3.8;
	const bool bWheel=Clock-WheelAt<5.;
	Treadle+=Delta*(bLoom ? 1.29 : .36);
	Turned=FMath::Fmod(Turned+Delta*(bWheel ? 164. : 11.),360.);
	for (const FDisplay& Item : Displays)
	{
		auto* Object=Item.Mesh.Get();
		if (!Object) { continue; }
		const int32 I=Item.Outlet;
		FVector At=FVector::ZeroVector;
		double Face=180.,Rotate=0.,Height=1.,Width=1.,Depth=1.;
		bool bShow=true;
		switch (Item.Part)
		{
		case EPart::Flag:
			At=FVector(-3.344,.061+.573*(Shown.Outlet-1),1.316);
			Face=90.;
			bShow=Meter.Active() || Meter.Ready(Clock);
			break;
		case EPart::Wheel:
			At=FVector(6.824,-.327,.986);
			Face=Turned;
			break;
		case EPart::Shuttle:
			At=FVector(-2.551,16.395+.422*FMath::Tanh(2.49*FMath::Sin(Treadle*2.*UE_DOUBLE_PI)),1.423);
			Face=90.;
			break;
		case EPart::Clock:
			At=FVector(3.05,11.034,2.316);
			Rotate=(12.-Hour)*15.;
			break;
		case EPart::Hand:
			At=FVector(2.097,11.06,1.426);
			Rotate=Meter.Pointer(Clock);
			break;
		case EPart::Jaw:
			At=FVector(X[Shown.Outlet],11.372,Datum+Shown.Measures*Rain::Pitch);
			bShow=Meter.Active() && !Meter.HasWater() && Meter.Step!=Rain::EStep::Delivered;
			break;
		case EPart::Cock:
			At=FVector(X[I]-.508,11.357,-2.157);
			Rotate=-114.*Meter.Valve(I,Clock);
			break;
		case EPart::Water:
			At=FVector(X[I],11.164,Datum);
			Height=FMath::Max(.065,Meter.Gauge(I,Clock)*Rain::Pitch);
			break;
		case EPart::Stream:
			bShow=Meter.Valve(I,Clock)>.05;
			At=FVector(X[I],11.164,Datum+1.383);
			Height=.997+.087*FMath::Sin(13.74*Clock);
			break;
		case EPart::Fall:
		case EPart::Foam:
		{
			// Join the copper inlet to the changing waterline. A final
			// narrow thread follows the lever for its closing stroke.
			const double Valve=Meter.Valve(I,Clock);
			bShow=Valve>.05;
			if (!bShow) { break; }
			const double Top=FMath::Max(.065,Meter.Gauge(I,Clock)*Rain::Pitch);
			const double Flow=Valve*(.879+.084*FMath::Sin(17.917*Clock)+.036*FMath::Sin(36.41*Clock));
			At=FVector(X[I]+.005*FMath::Sin(35.31*Clock),11.174,Datum+Top-.008);
			if (Item.Part==EPart::Fall)
			{
				Width=.118*Flow;
				Depth=.187*Flow;
				Height=1.371-Top;
			}
			else
			{
				Width=Depth=.84*Flow;
				Height=FMath::Min(.512*Flow,(1.347-Top)*4.14);
				Face=FMath::Fmod(Clock*132.,360.);
			}
			break;
		}
		case EPart::Stamp:
			At=FVector(.128,11.366,-1.859);
			Rotate=147.*Meter.Stamp(Clock);
			break;
		}
		if (bShow)
		{
			// A positive in-plane angle turns the top of the hand to
			// the left. Imported Y is reflected in the site's frame.
			const FTransform Pose=ASpaceSite::InstanceLocalTransform(SitePoint(At),Face+14.,-Rotate,
				0.,FVector(Width,Depth,Height),true);
			if (!Object->GetRelativeTransform().Equals(Pose,1.e-5))
			{
				Object->SetRelativeTransform(Pose,false,nullptr,ETeleportType::TeleportPhysics);
			}
		}
		if (bShow!=Object->IsVisible()) { Object->SetVisibility(bShow); }
	}
	LastDisplay=Clock;
}

bool FSpaceRainHouse::Present(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	if (Site.IsHidden() || By.IsAboard() || By.IsRiding() || By.IsSeatedInShip() || By.IsDown()) { return false; }
	if (FVector::DistSquared(By.GetActorLocation(),World(Site,{3.,9.,.0}))>17500.*17500.) { return false; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	return Game && Game->IsPlayerCharacter(&By);
}

bool FSpaceRainHouse::SamePilot(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	if (Bearer.Get()!=&By || !Present(Site,By)) { return false; }
	auto* Current=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->PlayerShip();
	return bHadShip ? Ship.IsValid() && Ship.Get()==Current : !Current;
}

void FSpaceRainHouse::Cancel()
{
	if (Meter.Cancel()!=Rain::EEvent::None) { ++Revision; }
	Bearer.Reset();
	Ship.Reset();
	bHadShip=false;
	StopAudio();
}

void FSpaceRainHouse::Tick(ASpaceSite& Site)
{
	auto* WorldRef=Site.GetWorld();
	if (!WorldRef || Site.IsHidden() || (Displays.IsEmpty() && !Meter.Active()))
	{
		if (Sound) { StopAudio(); }
		return;
	}
	auto* Game=WorldRef->GetAuthGameMode<ASpaceGameMode>();
	auto* Walker=Game ? Game->PlayerCharacter() : nullptr;
	const double Clock=WorldRef->GetAudioTimeSeconds();
	if (Meter.Active())
	{
		if (!IsValid(Walker) || !SamePilot(Site,*Walker)) { Cancel(); }
		else
		{
			const auto Event=Meter.Advance(Clock);
			if (Event!=Rain::EEvent::None) { OnEvent(*Game,Site,Event,Clock); }
		}
	}
	if (!IsValid(Walker) || Displays.IsEmpty())
	{
		if (Sound) { StopAudio(); }
		return;
	}
	const FVector Eye=Local(Site,Walker->InteractionHeadCm());
	if (FVector::DistSquared(Eye,FVector(3.,9.,.0))>41.*41.)
	{
		if (Sound) { StopAudio(); }
		if (Clock-LastDisplay>2.)
		{
			Displays.RemoveAllSwap([](const FDisplay& Item){ return !Item.Mesh.IsValid(); });
			Live.RemoveAllSwap([](const FLiveLamp& Item){ return !Item.Lamp.IsValid(); });
			LastDisplay=Clock;
		}
		return;
	}
	if (Clock-LastLight>=.21)
	{
		Light(Eye);
		LastLight=Clock;
	}
	if (LastDisplay<0. || Meter.Opening() || Clock-LastDisplay>=.015)
	{
		Animate(Site,Clock);
		UpdateAudio(Site,*Walker,Eye,Clock);
	}
}


bool FSpaceRainHouse::Passage(const ASpaceSite& Site,FVector FloorCm,bool bTreads) const
{
	// Most Mos Karran residents are hundreds of metres from this corner.
	if (FVector::DistSquared(FloorCm,Site.ToWorld({60.053,225.181,17.79}))>856.*856.) { return false; }
	const FVector P=Local(Site,FloorCm);
	return RainStair::Passage(P.X,P.Y,P.Z) && (!bTreads || RainStair::Flight(P.Y).Tread(P.X,P.Y));
}

bool FSpaceRainHouse::LeavePassage(const ASpaceSite& Site,FVector FloorCm,TArray<FVector>& Path) const
{
	const FVector P=Local(Site,FloorCm);
	const auto Route=RainStair::Exit(P.X,P.Y,P.Z);
	if (!Route.Size) { return false; }
	Path.Reset();
	for (int32 I=0;I<Route.Size;++I)
	{
		const auto& T=Route.Via[I];
		Path.Add(World(Site,{T.X,T.Y,T.Z}));
	}
	return true;
}

bool FSpaceRainHouse::AllowsPause(const ASpaceSite& Site,FVector From,FVector At) const
{
	const FVector Center=Site.ToWorld({55.361,218.882,17.79});
	if (FVector::DistSquared(At,Center)>1690.*1690. && FVector::DistSquared(From,Center)>1690.*1690.) { return true; }
	const FVector Goal=Local(Site,At);
	if (RainStair::Passage(Goal.X,Goal.Y,Goal.Z)) { return false; }
	// A shift break stays on the same level. This also stops someone
	// hailing a potter from the roof while walking past the stairwell.
	return FMath::Abs(Site.GetActorUpVector().Dot(At-From))<106.;
}

