#include "SpaceArcades.h"
#include "SpaceVenueWarmup.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"

namespace ArcadeArt
{
	static UStaticMeshComponent* Add(ASpaceSite& Site,const FSpaceArcades::FBranch& At,FVector Offset,
		const TCHAR* Label,float Range=2475.f)
	{
		const FString Path=FString::Printf(TEXT("/Game/Art/Modular/MeridianArcades/SM_ap01_%s.SM_ap01_%s"),Label,Label);
		UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
		if (!Mesh) { return nullptr; }
		auto* Piece=NewObject<UStaticMeshComponent>(&Site);
		Piece->SetupAttachment(Site.GetRootComponent());
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetStaticMesh(Mesh);
		Piece->SetRelativeTransform(ASpaceSite::InstanceLocalTransform(At.InSite(Offset),At.Yaw,.0,.0,1.,true));
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCanEverAffectNavigation(false);
		Piece->SetCastShadow(false);
		Piece->bAffectDistanceFieldLighting=false;
		Piece->SetCullDistance(Range);
		Piece->SetVisibility(false);
		Piece->RegisterComponent();
		return Piece;
	}
}

FVector FSpaceArcades::SiteM(const ASpaceSite& Site,FVector PositionCm)
{
	const FVector P=Site.GetActorTransform().InverseTransformPositionNoScale(PositionCm);
	return FVector(P.X,-P.Y,P.Z)*.01;
}

const FSpaceArcades::FBranch* FSpaceArcades::Near(FVector PointM) const
{
	for (const auto& Pair : Plots)
	{
		const auto& At=Pair.Value;
		if ((At.Origin-PointM).SizeSquared2D()>19.*19.) { continue; }
		const auto P=At.FromSite(PointM);
		if (P.Z>-.52 && P.Z<12.53 && FMath::Abs(P.X)<14.12 && FMath::Abs(P.Y)<10.04) { return &At; }
	}
	return nullptr;
}

const FSpaceArcades::FBranch* FSpaceArcades::Present(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	if (Site.IsHidden() || !Site.GetWorld() || By.IsAboard() || By.IsDown() || By.IsRiding() || By.IsSeatedInShip()) { return nullptr; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	return Game && Game->IsPlayerCharacter(&By) ? Near(SiteM(Site,By.InteractionHeadCm())) : nullptr;
}

bool FSpaceArcades::Current(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	if (Bearer.Get()!=&By || !Present(Site,By)) { return false; }
	const auto* Now=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->PlayerShip();
	return bHadShip ? Ship.IsValid() && Ship.Get()==Now : !Now;
}

void FSpaceArcades::Retain(const ASpaceSite& Site,const ASpaceCharacter& By)
{
	Bearer=&By;
	Ship=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->PlayerShip();
	bHadShip=Ship.IsValid();
}

void FSpaceArcades::ReleaseOrder()
{
	Order.Cancel();
	for (const auto& Entry : Displays)
	{
		if (Entry.Kind==EPart::Parcel && Entry.Mesh.IsValid()) { Entry.Mesh->SetVisibility(false); }
	}
}

void FSpaceArcades::Cancel(bool bLeave)
{
	if (bLeave) { Bookmark=FBookmark{}; }
	ReleaseOrder();
	Machine.Reset();
	bPoseDirty=true;
	Bearer.Reset();
	Ship.Reset();
	bHadShip=false;
}

bool FSpaceArcades::Loaded(EPart Part,int32 Plot,int32 Side) const
{
	return Displays.ContainsByPredicate([&](const FDisplay& Row)
	{
		return Row.Kind==Part && Row.Plot==Plot && Row.Side==Side && Row.Mesh.IsValid() && Row.Mesh->IsRegistered();
	});
}

void FSpaceArcades::Clock(ASpaceSite& Site,TArray<TObjectPtr<UStaticMeshComponent>>& Parts)
{
	const FBranch* Pilot=Find(FSpaceArcadeCard::Uptown);
	if (!Pilot || !Parts.IsEmpty()) { return; }
	// The marquee is visible from the station before furniture streaming.
	for (EPart Part : {EPart::Hour,EPart::Minute})
	{
		if (auto* Piece=ArcadeArt::Add(Site,*Pilot,{.0,Part==EPart::Minute ? -6.784 : -6.691,10.164},TEXT("hand"),21300.f))
		{
			Piece->SetRelativeScale3D(Part==EPart::Hour ? FVector(2.884,.935,2.217) : FVector(1.776,.924,3.212));
			Parts.Add(Piece);
			Displays.Add({Part,Pilot->Plot,0,Piece});
		}
	}
	Animate(Site,.0,true);
}

void FSpaceArcades::Stream(ASpaceSite& Site,const FSpaceCityBuildingInterior& Unit,double LampScale,
	TArray<TWeakObjectPtr<USceneComponent>>& Components)
{
	const auto* At=Find(FCString::Atoi(*Unit.BuildingId.Mid(3)));
	if (!At || !Site.GetWorld()) { return; }
	const TCHAR* const Windows[]={TEXT("ap01_tempo"),TEXT("ap01_selvedge"),TEXT("ap01_clement"),
		TEXT("ap01_orchid"),TEXT("ap01_lucent"),TEXT("ap01_trundle")};
	static_assert(UE_ARRAY_COUNT(Windows)==FSpaceArcadeCard::Shops);
	SpaceVenueWarmup::Entrance(TEXT("MeridianArcades"),
		{TEXT("ap01_stairs"),TEXT("ap01_markethall"),Windows[At->Left],Windows[At->Right]});
	Lights.RemoveAllSwap([](const FFixture& F){ return !F.Light.IsValid(); });
	Displays.RemoveAllSwap([](const FDisplay& F){ return !F.Mesh.IsValid(); });
	for (const auto& Lamp : Fixtures)
	{
		auto* Light=NewObject<UPointLightComponent>(&Site);
		Light->SetupAttachment(Site.GetRootComponent());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(ASpaceSite::SiteLocalCm(At->InSite(Lamp.Position),true));
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(static_cast<float>(Lamp.Lumens*LampScale));
		Light->SetLightColor(Lamp.Tint);
		Light->SetAttenuationRadius(Lamp.Radius*100.f);
		Light->SetSourceRadius(Lamp.Source*100.f);
		Light->SetCastShadows(false);
		Light->SetAffectTranslucentLighting(false);
		Light->SetVolumetricScatteringIntensity(0.f);
		Light->MaxDrawDistance=1780.f;
		Light->MaxDistanceFadeRange=514.f;
		Light->SetVisibility(false);
		Light->RegisterComponent();
		Components.Add(Light);
		Lights.Add({At->Plot,Lamp.Position,Light});
	}
	LastPosition=FVector(1.e8);
	auto Display=[&](EPart Part,FVector Offset,const TCHAR* Label,int32 Side=0)
	{
		if (auto* Piece=ArcadeArt::Add(Site,*At,Offset,Label))
		{
			Displays.Add({Part,At->Plot,Side,Piece});
			Components.Add(Piece);
		}
	};
	for (int32 Side : {-1,1}) { Display(EPart::Parcel,{11.18*Side,-5.022,.935},TEXT("parcel"),Side); }
	Display(EPart::Car,{9.541+Arcade::FMechanism::Span,6.309,10.032},TEXT("car"));
	if (At->Left==Arcade::Tempo) { Display(EPart::Pointer,{-10.799,-.988,5.787},TEXT("hand")); }
	Animate(Site,Site.GetWorld()->GetAudioTimeSeconds(),true);
}

void FSpaceArcades::Lighting(const FBranch* At,FVector PositionM)
{
	if ((PositionM-LastPosition).SizeSquared()<.367*.367) { return; }
	LastPosition=PositionM;
	Lights.RemoveAllSwap([](const FFixture& F){ return !F.Light.IsValid(); });
	for (const auto& Item : Lights)
	{
		const auto* Floor=Find(Item.Plot);
		if (!Floor) { continue; }
		const FVector P=Floor->FromSite(PositionM);
		const FVector L=Item.Position;
		const bool bOutside=At!=Floor;
		const bool bClose=FVector::DistSquared(P,L)<17.9*17.9;
		const bool bRoom=FMath::Abs(P.X)>5.844 && P.Z<8.375 && !bOutside;
		// Suppress isolated rooms beyond the slab. Retain adjacent floors
		// from the central stair, where both landings are in clear sight.
		const bool bUnder=bRoom && ((P.Z<4.253 && L.Z>4.4) || (P.Z>4.575 && L.Z<4.14));
		const bool bVisible=bClose && !bUnder && (!bOutside || P.Y<.0 || L.Z>=8.5);
		if (Item.Light->IsVisible()!=bVisible) { Item.Light->SetVisibility(bVisible); }
	}
}

void FSpaceArcades::Animate(const ASpaceSite& Site,double Time,bool bRefresh)
{
	const int32 Minute=FMath::FloorToInt(Site.GetSiteTimeOfDayHours()*60.);
	const bool bClock=ClockMinute!=Minute;
	const bool bMoved=bRefresh || Machine.Active() || bPoseDirty;
	const bool bSale=bRefresh || LastTicket!=Order.Revision();
	if (!bClock && !bMoved && !bSale) { return; }
	ClockMinute=Minute;
	bPoseDirty=false;
	LastTicket=Order.Revision();
	Displays.RemoveAllSwap([](const FDisplay& F){ return !F.Mesh.IsValid(); });
	for (const auto& Entry : Displays)
	{
		const auto* At=Find(Entry.Plot);
		if (!At) { continue; }
		if (Entry.Kind==EPart::Parcel)
		{
			if (bSale) { Entry.Mesh->SetVisibility(Order.At(Entry.Plot,Entry.Side)); }
			continue;
		}
		const bool bHere=Entry.Plot==Machine.Address;
		if (Entry.Kind==EPart::Car)
		{
			if (!bMoved) { continue; }
			const double Offset=bHere ? Machine.Car(Time) : Arcade::FMechanism::Span;
			const auto Pos=At->InSite({9.541+Offset,6.309,10.032});
			Entry.Mesh->SetRelativeLocation(ASpaceSite::SiteLocalCm(Pos,true));
		}
		else
		{
			double Degrees=.0;
			if (Entry.Kind==EPart::Pointer)
			{
				if (!bMoved) { continue; }
				Degrees=bHere ? Machine.Needle(Time) : .0;
			}
			else
			{
				if (!bClock && !bRefresh) { continue; }
				Degrees=Entry.Kind==EPart::Hour ? .5*(Minute%720) : 6.*(Minute%60);
			}
			const FQuat Point(FVector::RightVector,FMath::DegreesToRadians(Degrees));
			Entry.Mesh->SetRelativeRotation(FRotator(.0,-At->Yaw,.0).Quaternion()*Point);
		}
		if (!Entry.Mesh->IsVisible()) { Entry.Mesh->SetVisibility(true); }
	}
}

void FSpaceArcades::Tick(ASpaceSite& Site)
{
	if (!Site.GetWorld() || Site.IsHidden()) { return; }
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	auto* By=Game ? Game->PlayerCharacter() : nullptr;
	const bool Busy=Order.Pending() || Machine.Active();
	if (Busy && (!IsValid(By) || !Current(Site,*By))) { Cancel(false); }
	if (Bookmark.Plot) { GuideToPress(Site,By,Game ? &Game->ArcadeCard() : nullptr); }
	if (IsValid(By) && (!Lights.IsEmpty() || Busy))
	{
		const auto P=SiteM(Site,By->InteractionHeadCm());
		const auto* At=Near(P);
		if (!Lights.IsEmpty()) { Lighting(At,P); }
		if (Order.Pending())
		{
			const auto Ticket=Order.Ticket();
			const FVector Tray(11.18*Ticket.Side,-5.022,1.069);
			const double Distance=At ? FVector::Dist(At->FromSite(P),Tray) : 1.e8;
			Order.Validate(Game->ArcadeCard(),At && At->Plot==Ticket.Address && Loaded(EPart::Parcel,Ticket.Address,Ticket.Side),Distance);
		}
		if (Machine.Active() && (!At || !Machine.At(Game->ArcadeCard(),At->Plot)
			|| (Machine.Returning && Machine.Arrived(Site.GetWorld()->GetAudioTimeSeconds()))
			|| !Loaded(Machine.Running() ? EPart::Pointer : EPart::Car,At->Plot)))
		{
			Machine.Reset();
			bPoseDirty=true;
		}
	}
	Animate(Site,Site.GetWorld()->GetAudioTimeSeconds());
}
