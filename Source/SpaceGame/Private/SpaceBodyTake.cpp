#include "SpaceBodyTake.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBodyClips.h"
#include "SpaceBodySteps.h"
#include "SpaceBodyTape.h"
#include "SpaceCharacter.h"
#include "SpaceProps.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "SpaceWalks.h"

namespace
{
	struct FBodyCast { int32 Stage; const TCHAR* Role; double Near, From, To; int32 Walk = -1; };
	const FBodyCast BodyCasts[] = {
		{800, TEXT("colonist"), 0., -420., 330.}, {800, TEXT("mechanic"), -40., -590., 160.},
		{801, TEXT("guard"), 0., -400., 560.}, {801, TEXT("guard"), -60., -610., 350.},
		{802, TEXT("colonist"), 0., -430., 430.}, {802, TEXT("trader"), 6., 470., -390.}, {802, TEXT("mechanic"), -16., 190., 190.},
		{803, TEXT("colonist"), 0., -165., 0.}, {803, TEXT("guard"), -20., -55., 0.}, {803, TEXT("mechanic"), 0., 55., 0.}, {803, TEXT("trader"), -20., 165., 0.},
		{804, TEXT("colonist"), 0., -260., 690.}, {804, TEXT("mechanic"), -78., 690., -260.},
		{805, TEXT("trader"), 0., -330., 200.}, {805, TEXT("colonist"), -120., 420., -90.},
		// Six people cross a square, each in a manner of their own (SpaceWalks.h; without -Walks the same six in the walk everybody had).
		{806, TEXT("colonist"), 60., -430., 300., SpaceWalks::Pockets}, {806, TEXT("trader"), -20., 380., -340., SpaceWalks::Proud},
		{806, TEXT("mechanic"), -100., -300., 420., SpaceWalks::Folded}, {806, TEXT("colonist"), -180., 300., -420., SpaceWalks::Pockets},
		{806, TEXT("mechanic"), -260., -420., 330., SpaceWalks::Proud}, {806, TEXT("trader"), -340., 420., -330., SpaceWalks::Folded},
		{807, TEXT("mechanic"), 60., -430., 300., SpaceWalks::Tired}, {807, TEXT("colonist"), -20., 380., -340., SpaceWalks::BehindBack},
		{807, TEXT("trader"), -100., -300., 420., SpaceWalks::Relaxed}, {807, TEXT("mechanic"), -180., 300., -420., SpaceWalks::Plain},
		{807, TEXT("trader"), -260., -420., 330., SpaceWalks::Brisk}, {807, TEXT("colonist"), -340., 420., -330., SpaceWalks::Pockets},
		{808, TEXT("colonist"), 60., -430., 40., SpaceWalks::Relaxed}, {808, TEXT("trader"), 60., 430., 190., SpaceWalks::Pockets}, {808, TEXT("mechanic"), -400., -430., 400., SpaceWalks::Plain},
		// (These come towards the camera: how far to the side, and from where to where.)
		{809, TEXT("colonist"), -45., -700., 520., SpaceWalks::Relaxed}, {809, TEXT("mechanic"), 60., -980., 380., SpaceWalks::Pockets},
	};
}

void FSpaceBodyTake::Begin(const int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front)
{
	End();
	*this = {};
	Stage = Id;
	if (SpaceBodyTape::On()) { SpaceBodyClips::Write(); }
	const FVector Up = Site.GetActorUpVector();
	Base = FTransform(FRotationMatrix::MakeFromXZ(Front, Up).ToQuat(), Floor);
	UWorld* World = Site.GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	for (int32 I = 0; I < UE_ARRAY_COUNT(BodyCasts); ++I)
	{
		const FBodyCast& Cast = BodyCasts[I];
		if (Cast.Stage != Id) { continue; }
		const double Way = Cast.To > Cast.From ? 1. : -1.;
		const FVector At = Base.TransformPosition(Id == 809 ? FVector(Cast.From, Cast.Near, 0.) : FVector(Cast.Near, Cast.From, 0.)), Face = Id == 803 || Id == 809 ? Front : Base.GetUnitAxis(EAxis::Y)*Way;
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), At, Face.Rotation(), Params);
		if (!Person) { continue; }
		Person->SetActorTickEnabled(false);
		Person->Site = &Site;
		const uint32 Seed = SpaceWalks::SeedOf(Cast.Walk, 5309u+static_cast<uint32>(Id)*41u+static_cast<uint32>(I)*617u);
		Person->Stand(Cast.Role, Seed, At, Face, Up, Site.PlaceIndex(), true, Seed);
		Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
		if (AGameModeBase* Director = World->GetAuthGameMode()) { Person->BodyMesh()->AddTickPrerequisiteActor(Director); }
		Person->SetNearFaceSlotIndex(Company.Num());
		Person->ReadyForCloseup(true);
		FPlayer& Player = Company.AddDefaulted_GetRef();
		Player.Who = Person; Player.Along = Cast.From; Player.Way = Way;
	}
}

void FSpaceBodyTake::End()
{
	for (FPlayer& Player : Company) { if (ASpaceNpc* Person = Player.Who.Get()) { Person->Destroy(); } }
	Company.Reset();
	if (AActor* Stand = Set.Get()) { Stand->Destroy(); }
}

void FSpaceBodyTake::Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt, const double Duration)
{
	const FVector Up = Base.GetUnitAxis(EAxis::Z), Front = Base.GetUnitAxis(EAxis::X), Right = Base.GetUnitAxis(EAxis::Y);
	double Middle = 0.;
	int32 First = 0;
	while (BodyCasts[First].Stage != Stage) { ++First; }
	for (int32 I = 0; I < Company.Num(); ++I)
	{
		FPlayer& Player = Company[I];
		ASpaceNpc* Person = Player.Who.Get();
		if (!Person) { continue; }
		const FBodyCast& Cast = BodyCasts[First+I];
		Person->NearCm = 320.;
		if (!Player.bPlaced)
		{
			FVector Ground;
			if (!Person->FloorUnder(Person->FloorAt, Ground)) { continue; }
			Person->Place(Ground, Stage == 803 || Stage == 809 ? Front : Right*Player.Way);
			Player.bPlaced = true;
		}
		if (Stage == 804 && Player.bPlaced && !Set.IsValid())
		{
			FActorSpawnParameters Params;
			Params.ObjectFlags |= RF_Transient;
			AActor* Stand = Site.GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
			USceneComponent* Root = NewObject<USceneComponent>(Stand);
			Root->SetMobility(EComponentMobility::Movable);
			Stand->SetRootComponent(Root);
			Root->RegisterComponent();
			Root->SetWorldTransform(Base);
			Set = Stand;
			const double High = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Up);
			const auto Block = [&](const FVector& Size, const FVector& At, const FQuat& Turn)
			{
				USceneComponent* Part = SpaceBuild::AddShape(Stand, Root, TEXT("Cube"), Size, FVector::ZeroVector, FRotator::ZeroRotator, FLinearColor(.24f, .25f, .26f), .1f, .7f, FLinearColor::Black);
				Part->SetWorldLocationAndRotation(Base.TransformPosition(At+FVector(0., 0., High)), Base.GetRotation()*Turn);
				if (UPrimitiveComponent* Solid = ::Cast<UPrimitiveComponent>(Part)) { Solid->SetCollisionProfileName(TEXT("BlockAll")); }
			};
			for (int32 Tread = 0; Tread < 3; ++Tread) { const double Y = 60.+34.*Tread; Block(FVector(230., 320.-Y, 15.), FVector(-38., .5*(320.+Y), 7.5+15.*Tread), FQuat::Identity); }
			const FVector Along = FVector(0., 240., -45.).GetSafeNormal(), Out = FVector(0., 45., 240.).GetSafeNormal();
			Block(FVector(230., 244.2, 12.), FVector(-38., 440., 22.5)-Out*6., FRotationMatrix::MakeFromYZ(Along, Out).ToQuat());
		}
		if (Stage == 809)
		{
			// As the site does it: a plain figure until they are near, then the body in full, in the middle of a step.
			const double Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Front), Far = 1000.-Along;
			Person->NearCm = Far;
			if (!Person->HasAppearance()) { Person->BuildAppearance(true); }
			else if (Person->HasDistantBody() && Far < 900. && Person->ReadyForCloseup(true))
			{
				Person->ReleaseAppearance(true); Person->BuildAppearance(false); ++Stops;
				UE_LOG(LogTemp, Display, TEXT("[swap] %u at %.0f cm, frame %llu, %.2f s"), Person->GetUniqueID(), Far, GFrameCounter, Time);
			}
			Person->SetAppearanceDetail(Far, false, false);
			const double Goes = Time > .5 && Along < Cast.To ? Person->GatherSpeed(128., Dt) : 0.;
			if (Goes > 0.) { Person->Advance(Front, Goes, Dt); }
			Person->Present(Dt, Goes, Goes > 0. ? Front : FVector::ZeroVector, Front, false);
			++Rows;
			continue;
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		if (!Person->HasAppearance()) { continue; }
		if (Stage == 808)
		{
			// Out by the way, round the corner, a rest at the end of it, and home again.
			double Goes = 0.;
			FVector Look = Person->Facing;
			if (Time > .8+.6*I)
			{
				Person->bSoftSteps = true;
				if (Person->Way.IsEmpty() && (!Player.Next || (Player.Rest += Dt) > 2.4))
				{
					Player.Rest = 0.; Stops += Player.Next > 0;
					const auto Go = [&](double X, double Y) { FVector Ground; const FVector At = Base.TransformPosition(FVector(X, Y, 0.)); Person->Way.Add(Person->FloorUnder(At, Ground) ? Ground : At); };
					const bool bOut = !(Player.Next++ & 1), bCorner = I < 2;
					if (bCorner) { Go(Cast.Near, Cast.To); }
					if (bOut) { Go(bCorner ? Cast.Near-300. : Cast.Near, Cast.To); } else { Go(Cast.Near, Cast.From); }
					Person->ErrandAt = Person->Way.Last();
					Person->bPavementRoute = true;
				}
				if (!Person->Way.IsEmpty())
				{
					Goes = 128.*Person->GetActorScale3D().X;
					const bool bStreet = !FSpaceBodySteps::SetsOff(*Person);
					if (!(bStreet ? Person->WalkPavement(Dt, Goes, Look) : Person->FollowRoute(Goes, Dt))) { Goes = 0.; }
					if (!bStreet) { Look = Person->MoveDir; }
				}
			}
			Player.Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Right);
			Person->Present(Dt, Goes, Goes > 0. ? Person->MoveDir : FVector::ZeroVector, Look, false);
			++Rows;
			continue;
		}
		if (Stage == 804 || Stage == 802 || Stage == 805)
		{
			// Sent on by the way everybody in a place is sent, with the turn at each end left to them.
			double Goes = 0.;
			if (Time > .8+.35*I && Cast.To != Cast.From)
			{
				Person->bSoftSteps = true;
				if (Stage == 805)
				{
					// One goes round a corner and stops there, and comes back; the other thinks better of it half way, without stopping first.
					const auto Go = [&](double X, double Y) { FVector Ground; const FVector At = Base.TransformPosition(FVector(X, Y, 0.)); Person->Way.Add(Person->FloorUnder(At, Ground) ? Ground : At); };
					const double Y = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Right);
					if (I && Player.Next && !Person->Way.IsEmpty() && ((Player.Next & 1) ? Y < Cast.To : Y > Cast.From-90.)) { Person->Way.Reset(); }
					else if (!I && Player.Next && Person->Way.IsEmpty() && Player.Rest < 1.8) { Player.Rest += Dt; }
					if (Person->Way.IsEmpty() && (I || !Player.Next || Player.Rest >= 1.8))
					{
						Player.Rest = 0.; Stops += Player.Next > 0;
						const bool bOut = !(Player.Next++ & 1);
						if (I) { Go(Cast.Near, bOut ? -430. : Cast.From+60.); }
						else if (bOut) { Go(Cast.Near, Cast.To); Go(Cast.Near-280., Cast.To+20.); }
						else { Go(Cast.Near, Cast.To); Go(Cast.Near, Cast.From); }
					}
				}
				else if (Person->Way.IsEmpty())
				{
					const double End = Player.Next++ & 1 ? Cast.From : Cast.To;
					const auto Go = [&](double X, double Y) { FVector Ground; const FVector At = Base.TransformPosition(FVector(X, Y, 0.)); Person->Way.Add(Person->FloorUnder(At, Ground) ? Ground : At); };
					if (I && Stage == 804 && Player.Next > 1) { Go(Player.Next & 1 ? 150. : -200., End == Cast.From ? Cast.To : Cast.From); Go(Cast.Near, End == Cast.From ? Cast.To : Cast.From); }
					Go(Cast.Near, End);
					Stops += Player.Next > 1;
				}
				Goes = I ? 118. : 131.;
				if (Person->Way.IsEmpty() || !Person->FollowRoute(Goes, Dt)) { Goes = 0.; }
			}
			Player.Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Right);
			Person->Present(Dt, Goes, Goes > 0. ? Person->MoveDir : FVector::ZeroVector, Goes > 0. ? Person->MoveDir : Cast.To == Cast.From ? Front : Person->Facing, false);
			if (I == 0) { Middle = Player.Along; }
			++Rows;
			continue;
		}
		const bool bRun = Stage == 801;
		const double Pace = bRun ? 340. : Cast.Walk >= 0 ? 128. : I ? 118. : 131.;
		double Speed = 0.;
		if (Stage != 803 && Time > .8+.35*I && (Player.Rest -= Dt) <= 0.)
		{
			const FVector Go = Right*Player.Way;
			Speed = Person->GatherSpeed(Pace, Dt);
			Person->Advance(Go, Speed, Dt);
			Player.Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Right);
			const double Low = FMath::Min(Cast.From, Cast.To), High = FMath::Max(Cast.From, Cast.To);
			const bool bEnd = Player.Way > 0. ? Player.Along >= High : Player.Along <= Low;
			// At the ends they stop and stand a while, facing on, then turn.
			if (bEnd) { Player.Way = -Player.Way; Player.Rest = bRun ? 4.2 : 2.6; ++Stops; }
		}
		const bool bStands = Speed <= 0.;
		const FVector Look = Stage == 803 ? Front : bStands && Player.Rest > .9 ? -Right*Player.Way : Right*Player.Way;
		Person->Present(Dt, Speed, bStands ? FVector::ZeroVector : Right*Player.Way, Look, bRun);
		static const bool bEveryFrame = FParse::Param(FCommandLine::Get(), TEXT("BodyEveryFrame"));
		if (bRun && I == 1 && !bEveryFrame) { Person->BodyMesh()->SetComponentTickInterval(.1f); }
		Middle += Player.Along/Company.Num();
		++Rows;
	}
	const double Look = Stage == 800 || Stage == 801 || Stage == 804 || Stage == 805 ? Middle : 0.;
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, Look, Id=Stage](ACameraActor& Lens, ASpaceCharacter&)
	{
		if (Id == 809)
		{
			const FVector From = Frame.TransformPosition(FVector(1000., 0., 165.)), To = Frame.TransformPosition(FVector(0., 0., 95.));
			Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(To-From, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(24.f);
			return;
		}
		const FVector Pivot(0., Look, 88.), Eye(Id == 803 ? 380. : Id >= 806 ? 560. : 400., Look+(Id == 803 ? 90. : Id >= 806 ? 150. : 0.), Id >= 806 ? 150. : 112.);
		const FVector At = Frame.TransformPosition(Eye);
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Frame.TransformPosition(Pivot)-At, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(62.f);
	});
}

bool FSpaceBodyTake::Finish(FString& Note) const
{
	Note = FString::Printf(TEXT("people=%d rows=%d stops=%d"), Company.Num(), Rows, Stops);
	return Rows > 200 && (Stage == 803 || Stops >= 2);
}
