#include "SpaceArcades.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "SpaceArcadePrints.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"

// Marks are per-visit. Don't take over a guide, a courier's directions,
// the hotel clock, or an active transfer. Ordinary visits never route.
namespace ArcadeGuide
{
	static int32 Side(const FSpaceArcades::FBranch& Branch,int32 Shop)
	{
		return Branch.Left==Shop ? -1 : Branch.Right==Shop ? 1 : 0;
	}
	static FVector Position(const FSpaceArcades::FBranch& Branch,int32 Shop)
	{
		return Branch.InSite({11.664*Side(Branch,Shop),1.143,4.4});
	}
	static FVector Feet(const ASpaceSite& Site,const ASpaceCharacter& Walker)
	{
		return Walker.GetActorLocation()-Site.GetActorUpVector()*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

const FSpaceArcades::FBranch* FSpaceArcades::NearestPress(const FVector& FromM,int32 Shop) const
{
	const FBranch* Nearest=nullptr;
	double Best=1.e24;
	for (const auto& Pair : Plots)
	{
		const auto& Place=Pair.Value;
		if (!ArcadeGuide::Side(Place,Shop)) { continue; }
		const double Range=FVector::DistSquared(FromM,ArcadeGuide::Position(Place,Shop));
		if (Range<Best || (Range==Best && Nearest && Place.Plot<Nearest->Plot))
		{
			Nearest=&Place;
			Best=Range;
		}
	}
	return Nearest;
}

void FSpaceArcades::VisitPress(const ASpaceSite& Site,ASpaceCharacter& By,int32 Shop)
{
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || !FSpaceArcadeCard::Valid(Shop) || Game->ArcadeCard().Printed(Shop)) { return; }
	const auto* Here=NearestPress(SiteM(Site,By.GetActorLocation()),Shop);
	if (!Here) { return; }
	Bookmark=FBookmark{};
	Bookmark.Owner=&By;
	Bookmark.Session=Game->ArcadeCard().Session();
	Bookmark.Plot=Here->Plot;
	Bookmark.Shop=Shop;
	Bookmark.Expiry=Site.GetWorld()->GetAudioTimeSeconds()+540.;
	Bookmark.Since=-30.;
}

void FSpaceArcades::GuideToPress(const ASpaceSite& Site,const ASpaceCharacter* By,const FSpaceArcadeCard* Card)
{
	const auto* Here=Find(Bookmark.Plot);
	const double Now=Site.GetWorld()->GetAudioTimeSeconds();
	if (!Here || !Card || Card->Session()!=Bookmark.Session || Card->Printed(Bookmark.Shop)
		|| !IsValid(By) || Bookmark.Owner.Get()!=By || By->IsAboard() || By->IsRiding()
		|| By->IsSeatedInShip() || By->IsDown() || Now>=Bookmark.Expiry)
	{
		Bookmark=FBookmark{};
		return;
	}
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || Game->Menu().IsOpen() || Game->LocalGuide.IsValid() || Game->WalkingGuide.IsValid()
		|| Order.Pending() || Machine.Running() || Card->Active()) { return; }
	const FVector World=ArcadeGuide::Feet(Site,*By);
	const FVector Floor=SiteM(Site,World);
	auto& Path=Bookmark.Path;
	while (Path.Num()>1 && FVector::DistSquared(Path[0],Floor)<.79*.79)
	{
		Bookmark.LastStep=Path[0];
		Path.RemoveAt(0);
	}
	const double Wait=Now-Bookmark.Since;
	const double Distance=FVector::DistSquared(Bookmark.LastStep,Floor);
	if (Wait<1.16 || (Distance<.55*.55 && Wait<12.)) { return; }
	if (!Path.IsEmpty() && FMath::PointDistToSegment(Floor,Bookmark.LastStep,Path[0])<1.577) { return; }
	if (Path.IsEmpty() && Wait<3.2) { return; }
	const FVector Mark=ArcadeGuide::Position(*Here,Bookmark.Shop);
	auto Route=Site.Directions(World,Site.ToWorld(Mark),By,nullptr,false);
	Path.Reset();
	for (const FVector& Step : Route) { Path.Add(SiteM(Site,Step)); }
	Bookmark.LastStep=Floor;
	Bookmark.Since=Now;
}

bool FSpaceArcades::PressHint(const ASpaceSite& Site,const ASpaceCharacter& By,FString& Title,FString& Hint,double& Degrees) const
{
	const auto* Here=Find(Bookmark.Plot);
	if (!Here || !FSpaceArcadeCard::Valid(Bookmark.Shop) || Bookmark.Owner.Get()!=&By) { return false; }
	const int32 Hand=ArcadeGuide::Side(*Here,Bookmark.Shop);
	const FVector Eye=By.InteractionHeadCm();
	const FVector Local=Here->FromSite(SiteM(Site,Eye));
	const bool Inside=FMath::Abs(Local.X)<14. && FMath::Abs(Local.Y)<10. && Local.Z>.0 && Local.Z<13.;
	const FVector Press=ArcadeGuide::Position(*Here,Bookmark.Shop);
	const bool Route=!Bookmark.Path.IsEmpty();
	const FVector Goal=Route ? Bookmark.Path[0] : Inside ? Press : Here->InSite({.0,-9.8,.0});
	const FVector Course=Site.ToWorld(Goal)-Eye;
	const FVector Up=Site.GetActorUpVector();
	const auto Ahead=FVector::VectorPlaneProject(By.LookDirection(),Up).GetSafeNormal();
	const auto Right=Up.Cross(Ahead);
	Degrees=FMath::RadiansToDegrees(FMath::Atan2(Course.Dot(Right),Course.Dot(Ahead)));
	const double Bearing=(SiteM(Site,Eye)-Press).Size2D();
	Title=FString::Printf(TEXT("%s    /    %s Arcade    %.0f m"),ArcadePrints::Plate[Bookmark.Shop].Shop,*Here->Title,Bearing);
	if (Inside)
	{
		if (Local.Z<4.6) { Hint=TEXT("Take the middle stairs to the first floor."); }
		else if (Local.Z>8.4) { Hint=TEXT("One flight down from the Ridge Line."); }
		else if (Local.X*Hand>6.) { Hint=TEXT("Look on the cabinet by the windows."); }
		else { Hint=Hand<0 ? TEXT("Left salon as you come up the stairs.") : TEXT("Right salon as you come up the stairs."); }
	}
	else if (Route)
	{
		const double Next=FVector::VectorPlaneProject(Course,Up).Size()*.01;
		Hint=FString::Printf(TEXT("Next turn    %.0f m    Look for the high glass roof."),Next);
	}
	else { Hint=TEXT("Bearing only    Find the entrance under the arch."); }
	return true;
}
