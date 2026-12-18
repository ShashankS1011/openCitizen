#include "SpaceCharacter.h"

#include "Engine/World.h"
#include "PlanetActor.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceShuttle.h"

namespace
{
	// Include the far moorings, rise and fall of lifts and the approach ramps.
	// Use the station transform, independent of the current origin and host body.
	bool InDeckField(const ASpaceSite* Site, const FVector& PositionCm)
	{
		constexpr double ReachCm = 75000.0;
		constexpr double HalfHeightCm = 11500.0;
		if (!IsValid(Site) || FVector::DistSquared(PositionCm, Site->GetActorLocation()) >
			ReachCm * ReachCm + HalfHeightCm * HalfHeightCm)
		{
			return false;
		}
		const FVector Local = Site->GetActorTransform().InverseTransformPositionNoScale(PositionCm);
		return FMath::Abs(Local.Z) <= HalfHeightCm && Local.SizeSquared2D() <= ReachCm * ReachCm;
	}
}

FVector ASpaceGameMode::StationUpAt(const FVector& PositionCm) const
{
	if (InDeckField(Station.Get(), PositionCm)) { return Station->GetActorUpVector(); }
	if (InDeckField(Anchorage.Get(), PositionCm)) { return Anchorage->GetActorUpVector(); }
	for (const TObjectPtr<ASpaceSite>& Port : ElsewhereSites)
	{
		if (InDeckField(Port.Get(), PositionCm))
		{
			const FSpacePlace& Place = System.Place(Port->PlaceIndex());
			if (Place.bExists && Place.Kind == FSpacePlace::EKind::Station) { return Port->GetActorUpVector(); }
		}
	}
	return FVector::ZeroVector;
}

FVector ASpaceCharacter::WalkUpAt(const FVector& PositionCm, bool* bOutDeck) const
{
	if (const FVector Up=FSpaceShuttle::SeatUp(*this); !Up.IsZero())
	{
		if (bOutDeck) { *bOutDeck=true; }
		return Up;
	}
	const ASpaceGameMode* Realm = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	// bAboard includes the threshold and lift cars. It changes in Tick before
	// we sample gravity, so the next frame off the ramp belongs to the port.
	const FVector DeckUp = bAboard && IsValid(Ship) ? Ship->GetActorUpVector()
		: (Realm ? Realm->StationUpAt(PositionCm) : FVector::ZeroVector);
	const bool bOnDeck = !DeckUp.IsZero();
	if (bOutDeck) { *bOutDeck = bOnDeck; }
	return bOnDeck ? DeckUp : (Planet ? Planet->UpAt(PositionCm) : GetActorUpVector());
}
