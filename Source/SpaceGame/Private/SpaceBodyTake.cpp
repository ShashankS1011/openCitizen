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
#include "SpaceBodyWaits.h"
#include "SpaceChangeOver.h"
#include "SpaceAnimInstance.h"
#include "Animation/AnimSequence.h"
#include "SpaceCarryLife.h"
#include "SpaceCharacter.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceDailyStreet.h"
#include "SpaceMetaHuman.h"
#include "SpaceProps.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "SpaceWalks.h"
#include "EngineUtils.h"
#include "Engine/DirectionalLight.h"

namespace
{
	struct FBodyCast { int32 Stage; const TCHAR* Role; double Near, From, To; int32 Walk = -1; TCHAR Sex = 0; SpaceDaily::EAct Act = SpaceDaily::EAct::None; double Load = -1.; };
	const FBodyCast BodyCasts[] = {
		{800, TEXT("colonist"), 0., -420., 330.}, {800, TEXT("mechanic"), -40., -590., 160.},
		{801, TEXT("guard"), 0., -400., 560.}, {801, TEXT("guard"), -60., -610., 350.},
		{802, TEXT("colonist"), 0., -430., 430.}, {802, TEXT("trader"), 6., 470., -390.}, {802, TEXT("mechanic"), -16., 190., 190.},
		{803, TEXT("colonist"), 0., -165., 0.}, {803, TEXT("guard"), -20., -55., 0.}, {803, TEXT("mechanic"), 0., 55., 0.}, {803, TEXT("trader"), -20., 165., 0.},
		// -StandRow: eight beside one another who have nothing to do, each in another of the captured waits (SpaceBodyWaits.h).
		{1803, TEXT("colonist"), 0., -385., 0.}, {1803, TEXT("mechanic"), 0., -275., 0.}, {1803, TEXT("trader"), 0., -165., 0.}, {1803, TEXT("worker"), 0., -55., 0.},
		{1803, TEXT("trader"), 0., 55., 0.}, {1803, TEXT("colonist"), 0., 165., 0.}, {1803, TEXT("worker"), 0., 275., 0.}, {1803, TEXT("mechanic"), 0., 385., 0.},
		// -TalkRow: two talk, two talk and a third comes up to them, and two wait, one with a bag. (A corner of the market is never the same corner twice: this is.)
		{3803, TEXT("colonist"), 0., -365., 0.}, {3803, TEXT("trader"), 0., -261., 0.}, {3803, TEXT("mechanic"), 0., -52., 0.}, {3803, TEXT("worker"), 0., 52., 0.}, {3803, TEXT("colonist"), -330., 10., 0.},
		{3803, TEXT("trader"), 0., 235., 0., -1, 0, SpaceDaily::EAct::CarryBag}, {3803, TEXT("mechanic"), 0., 365., 0.},
		// -PassRow: seven who stand about on both sides of a lane as wide as one person, between two handrails, and three who go up and down it.
		{4803, TEXT("colonist"), -54., -330., -330.}, {4803, TEXT("trader"), -54., -110., -110.}, {4803, TEXT("mechanic"), -50., 110., 110.}, {4803, TEXT("worker"), -56., 330., 330.},
		{4803, TEXT("mechanic"), 54., -220., -220.}, {4803, TEXT("colonist"), 50., 0., 0.}, {4803, TEXT("trader"), 54., 220., 220.},
		{4803, TEXT("worker"), 0., -520., 520.}, {4803, TEXT("colonist"), 40., 520., -520.}, {4803, TEXT("mechanic"), -40., -560., 520.},
		// -TwoFaces: the third stands beside the lens and is not in the picture.
		{2803, TEXT("colonist"), 0., -36., 0.}, {2803, TEXT("mechanic"), 0., 36., 0.}, {2803, TEXT("trader"), 245., 62., 0.},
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
		// (Load: which throw of the dice gives it to them, SpaceCarryLife.cpp.)
		{814, TEXT("colonist"), -120., -420., 520., SpaceWalks::Relaxed, TEXT('w')}, {814, TEXT("mechanic"), -40., -600., 420., SpaceWalks::Plain, TEXT('m')},
		{814, TEXT("trader"), 40., -780., 320., SpaceWalks::Brisk, TEXT('w'), SpaceDaily::EAct::CarryBag}, {814, TEXT("mechanic"), 120., -960., 220., SpaceWalks::Plain, TEXT('m'), SpaceDaily::EAct::CarryToolbox},
		// -OneComes: one alone, from fifteen metres to two, for the moment in which the painted figure becomes the body in full.
		{2814, TEXT("colonist"), 0., -500., 800., SpaceWalks::Relaxed, TEXT('w')},
		{815, TEXT("colonist"), -120., 40., 40., SpaceWalks::Relaxed, TEXT('w')}, {815, TEXT("mechanic"), 120., 40., 40., SpaceWalks::Plain, TEXT('m'), SpaceDaily::EAct::ReadPad},
		{815, TEXT("colonist"), 40., -560., 420., SpaceWalks::Relaxed, TEXT('w'), SpaceDaily::EAct::None, .9}, {815, TEXT("worker"), -40., -300., 480., SpaceWalks::Plain, TEXT('m'), SpaceDaily::EAct::None, .05},
	};
	bool Talkers() { static const bool bTalk = FParse::Param(FCommandLine::Get(), TEXT("TalkRow")); return bTalk; }
	bool Passed() { static const bool bPass = FParse::Param(FCommandLine::Get(), TEXT("PassRow")); return bPass; }
	bool InRow() { static const bool bRow = FParse::Param(FCommandLine::Get(), TEXT("StandRow")); return bRow || Talkers() || Passed(); }
	bool TwoFaces() { static const bool bTwo = FParse::Param(FCommandLine::Get(), TEXT("TwoFaces")); return bTwo; }
	bool FaceActs() { static const bool bActs = FParse::Param(FCommandLine::Get(), TEXT("FaceActs")); return bActs; }
	bool OneComes() { static const bool bOne = FParse::Param(FCommandLine::Get(), TEXT("OneComes")); return bOne; }
	int32 CastOf(const int32 Id) { return Id == 814 && OneComes() ? 2814 : Id == 803 && TwoFaces() ? 2803 : Id == 803 && Talkers() ? 3803 : Id == 803 && Passed() ? 4803 : Id == 803 && InRow() ? 1803 : Id; }
	bool Nears(const int32 Id) { return Id == 809 || Id >= 814; }
}

bool FSpaceBodyTake::Close() { static const bool bClose = FParse::Param(FCommandLine::Get(), TEXT("StandClose")); return bClose; }
bool FSpaceBodyTake::Row() { return InRow(); }
bool FSpaceBodyTake::Faces() { return TwoFaces(); }

/** -FaceSun: both look towards the sun, to see whether they screw their eyes up, and how far. */
static FVector SunSide(const ASpaceSite& Site, const FVector& Ahead, const FVector& Up)
{
	if (TActorIterator<ADirectionalLight> It(Site.GetWorld()); It)
	{
		const FVector To = -It->GetActorForwardVector();
		UE_LOG(LogTemp, Display, TEXT("[faces] the sun stands %.0f degrees high"), FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(To | Up, -1., 1.))));
		return FVector::VectorPlaneProject(To, Up).GetSafeNormal(UE_SMALL_NUMBER, Ahead);
	}
	return Ahead;
}

void FSpaceBodyTake::Begin(const int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Ahead)
{
	End();
	*this = {};
	Stage = Id;
	if (SpaceBodyTape::On()) { SpaceBodyClips::Write(); }
	const FVector Up = Site.GetActorUpVector();
	const FVector Front = Id == 803 && TwoFaces() && FParse::Param(FCommandLine::Get(), TEXT("FaceShade")) ? Ahead.RotateAngleAxis(150., Up) : Id == 803 && TwoFaces() && FParse::Param(FCommandLine::Get(), TEXT("FaceSun")) ? SunSide(Site, Ahead, Up) : Ahead;
	Base = FTransform(FRotationMatrix::MakeFromXZ(Front, Up).ToQuat(), Floor);
	UWorld* World = Site.GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	for (int32 I = 0; I < UE_ARRAY_COUNT(BodyCasts); ++I)
	{
		const FBodyCast& Cast = BodyCasts[I];
		if (Cast.Stage != CastOf(Id) || (Id == 803 && Close() && !Company.IsEmpty())) { continue; }
		const double Way = Cast.To > Cast.From ? 1. : -1.;
		const FVector At = Base.TransformPosition(Nears(Id) ? FVector(Cast.From, Cast.Near, 0.) : FVector(Cast.Near, Id == 803 && Close() ? 0. : Cast.From, 0.)), Face = CastOf(Id) == 2803 && Cast.Near > 0. ? -Front : Id == 803 || Nears(Id) ? Front : Base.GetUnitAxis(EAxis::Y)*Way;
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), At, Face.Rotation(), Params);
		if (!Person) { continue; }
		Person->SetActorTickEnabled(false);
		Person->Site = &Site;
		uint32 Seed = SpaceWalks::SeedOf(Id == 803 && (Close() || InRow() || TwoFaces()) ? SpaceWalks::Plain : Cast.Walk, 5309u+static_cast<uint32>(Id)*41u+static_cast<uint32>(I)*617u);
		for (int32 Tries = 0; Cast.Sex && Tries < 200 && SpaceMetaHuman::UseUpperVoiceSet(Cast.Role, static_cast<int32>(Seed)) != (Cast.Sex == TEXT('w')); ++Tries) { Seed = SpaceWalks::SeedOf(Cast.Walk, Seed+1u); }
		Person->Stand(Cast.Role, Seed, At, Face, Up, Site.PlaceIndex(), true, Seed);
		Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
		if (AGameModeBase* Director = World->GetAuthGameMode()) { Person->BodyMesh()->AddTickPrerequisiteActor(Director); }
		// (Close by it is the stand alone that is looked at: nothing in their hands, and nothing to do.)
		if (CastOf(Id) == 2803) { Person->RoutineProfile.Personality.BaselineMood = I%2 ? ESpaceConversationMood::Neutral : ESpaceConversationMood::Cheerful; }
		// (-FaceActs: one reason after the other for the face to show something, never the same with both.)
		using SpaceDaily::EAct;
		if (CastOf(Id) == 2803 && FaceActs()) { FSpaceDailyLife::Script(*Person, I%2 ? TArray<EAct>{EAct::ShopThink, EAct::Yawn, EAct::BackOffOne, EAct::WipeBrow, EAct::PanelHeave, EAct::Pardon} : TArray<EAct>{EAct::Pardon, EAct::WipeBrow, EAct::ShopThink, EAct::PanelHeave, EAct::Yawn, EAct::BackOffOne}, 5., {}); }
		else if (CastOf(Id) == 4803 || (CastOf(Id) == 3803 && Cast.From < 200.)) { if (!Person->Daily) { Person->Daily = MakeShared<FSpaceDailyLife>(); } }
		else if (Id == 803 && (Close() || InRow() || TwoFaces())) { FSpaceDailyLife::Script(*Person, {EAct::None}, 999., {}); }
		if (Cast.Act != SpaceDaily::EAct::None) { FSpaceDailyLife::Script(*Person, {Cast.Act}, 99., {}); }
		if (Cast.Load >= 0.) { if (!Person->Daily) { Person->Daily = MakeShared<FSpaceDailyLife>(); } FSpaceCarryErrand::Haul(*Person, 0., Cast.Load); }
		Person->SetNearFaceSlotIndex(Company.Num());
		Person->ReadyForCloseup(true);
		FPlayer& Player = Company.AddDefaulted_GetRef();
		Player.Who = Person; Player.Along = Cast.From; Player.Way = Way;
	}
}

void FSpaceBodyTake::End()
{
	for (FPlayer& Player : Company) { if (ASpaceNpc* Person = Player.Who.Get()) { if (Person->Daily) { Person->Daily->Errand.Reset(); } Person->Destroy(); } }
	Company.Reset();
	if (AActor* Stand = Set.Get()) { Stand->Destroy(); }
}

void FSpaceBodyTake::Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt, const double Duration)
{
	const FVector Up = Base.GetUnitAxis(EAxis::Z), Front = Base.GetUnitAxis(EAxis::X), Right = Base.GetUnitAxis(EAxis::Y);
	double Middle = 0.;
	int32 First = 0;
	while (BodyCasts[First].Stage != CastOf(Stage)) { ++First; }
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
			Person->Place(Ground, Stage == 803 || Nears(Stage) ? Front : Right*Player.Way);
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
		if (Nears(Stage))
		{
			// As the site does it: a plain figure until they are near, then the body in full, in the middle of a step.
			const double Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Front), Far = 1000.-Along;
			Person->NearCm = Far;
			if (!Person->HasAppearance()) { Person->BuildAppearance(true); }
			else if (Person->HasDistantBody() && (Cast.To == Cast.From ? Time > 2.5+I : Far < 900.) && Person->ReadyForCloseup(true))
			{
				const auto Kept = SpaceChangeOver::Keep(*Person);
				Person->ReleaseAppearance(true); Person->BuildAppearance(false); ++Stops;
				SpaceChangeOver::Dissolve(*Person, Kept);
				UE_LOG(LogTemp, Display, TEXT("[swap] %u %s %s at %.0f cm, frame %llu, %.2f s%s"), Person->GetUniqueID(), SpaceMetaHuman::UseUpperVoiceSet(Cast.Role, static_cast<int32>(Person->AppearanceSeed)) ? TEXT("woman") : TEXT("man"), Cast.Role, Far, GFrameCounter, Time,
					FSpaceCarryErrand::Of(*Person) ? TEXT(", with a load") : TEXT(""));
			}
			Person->SetAppearanceDetail(Far, false, false);
			const double Goes = Time > .5 && Along < Cast.To ? Person->GatherSpeed(FSpaceCarryErrand::Of(*Person) ? 100. : 128., Dt) : 0.;
			if (Goes > 0.) { Person->Advance(Front, Goes, Dt); }
			Person->Present(Dt, Goes, Goes > 0. ? Front : FVector::ZeroVector, Front, false);
			++Rows;
			continue;
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		if (!Person->HasAppearance()) { continue; }
		if (CastOf(Stage) == 3803)
		{
			const auto Of = [&](int32 At) { ASpaceNpc* One = Company.IsValidIndex(At) ? Company[At].Who.Get() : nullptr; return One && One->HasAppearance() ? One : nullptr; };
			if (!Player.Next && (I == 0 || I == 2) && Time > .2 && Of(I+1)) { Player.Next = FSpaceDailyStreet::Gather(*Person, *Of(I+1), Duration); }
			else if (!Player.Next && I == 4 && Time > 8. && Of(2)) { Player.Next = FSpaceDailyStreet::JoinIn(*Person, *Of(2), Duration); }
			double Goes = 0.; FVector Look = I < 4 ? Right*(I&1 ? -1. : 1.) : Front;
			if (I < 5) { FSpaceDailyStreet::Tick(*Person, Dt, false, Goes, Look); }
			if ((Player.Rest -= Dt) <= 0. && Person->Daily) { Player.Rest = 5.; UE_LOG(LogTemp, Display, TEXT("[row] %.0f s: %u, number %d, talk began %d, %s"), Time, Person->GetUniqueID(), I, Player.Next, ANSI_TO_TCHAR(SpaceDaily::ActOf(Person->Daily->Shown().Shown.Act).Words)); }
			Person->Present(Dt, Goes, Goes > 0. ? Person->MoveDir : FVector::ZeroVector, Look, false);
			++Rows;
			continue;
		}
		if (CastOf(Stage) == 4803)
		{
			if (Player.bPlaced && !Set.IsValid())
			{
				// (With the sides open they went round the outside, and nobody was ever in the way.)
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
				const auto Bar = [&](const FVector& Size, const FVector& At)
				{
					USceneComponent* Part = SpaceBuild::AddShape(Stand, Root, TEXT("Cube"), Size, FVector::ZeroVector, FRotator::ZeroRotator, FLinearColor(.24f, .25f, .26f), .1f, .7f, FLinearColor::Black);
					Part->SetWorldLocationAndRotation(Base.TransformPosition(At+FVector(0., 0., High)), Base.GetRotation());
					if (UPrimitiveComponent* Solid = ::Cast<UPrimitiveComponent>(Part)) { Solid->SetCollisionProfileName(TEXT("BlockAll")); }
				};
				for (const double Side : {-150., 150.})
				{
					Bar(FVector(4., 880., 4.), FVector(Side, 0., 102.));
					for (int32 Post = 0; Post < 5; ++Post) { Bar(FVector(4., 4., 100.), FVector(Side, 220.*Post-440., 50.)); }
				}
			}
			double Goes = 0.;
			FVector Look = Cast.Near > 0. ? Right*(I&1 ? 1. : -1.) : Front;
			if (Cast.To == Cast.From)
			{
				const APlayerController* Eyes = Site.GetWorld()->GetFirstPlayerController();
				FSpaceDailyStreet::GiveRoom(*Person, Eyes ? Eyes->GetPawn() : nullptr, Dt, Goes, Look);
			}
			else
			{
				Person->bSoftSteps = true;
				Look = Person->Facing;
				if (Time > 1.+2.6*(I-7) && Person->Way.IsEmpty() && (!Player.Next || (Player.Rest += Dt) > 1.6))
				{
					FVector Ground; const FVector At = Base.TransformPosition(FVector(Cast.Near, Player.Next++ & 1 ? Cast.From : Cast.To, 0.));
					Player.Rest = 0.; Stops += Player.Next > 1;
					Person->Way.Add(Person->FloorUnder(At, Ground) ? Ground : At);
				}
				if (!Person->Way.IsEmpty())
				{
					Goes = 124.*Person->GetActorScale3D().X;
					if (Person->FollowRoute(Goes, Dt)) { Look = Person->MoveDir; } else { Goes = 0.; }
				}
			}
			Player.Along = FVector::DotProduct(Person->FloorAt-Base.GetLocation(), Right);
			Person->Present(Dt, Goes, Goes > 0. ? Person->MoveDir : FVector::ZeroVector, Look, false);
			++Rows;
			continue;
		}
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
		const FVector Look = CastOf(Stage) == 2803 && Cast.Near > 0. ? -Front : Stage == 803 ? Front : bStands && Player.Rest > .9 ? -Right*Player.Way : Right*Player.Way;
		Person->Present(Dt, Speed, bStands ? FVector::ZeroVector : Right*Player.Way, Look, bRun);
		static const bool bEveryFrame = FParse::Param(FCommandLine::Get(), TEXT("BodyEveryFrame"));
		if (bRun && I == 1 && !bEveryFrame) { Person->BodyMesh()->SetComponentTickInterval(.1f); }
		Middle += Player.Along/Company.Num();
		++Rows;
	}
	if (CastOf(Stage) == 2803 && Company.Num() == 3) { Talks(Time, Dt, Duration); }
	// (Whoever made room for somebody going by stays in the picture.)
	if (const ASpaceNpc* One = Stage == 803 && Close() && !Company.IsEmpty() ? Company[0].Who.Get() : nullptr) { Aside = FMath::VInterpTo(Aside, Base.InverseTransformPosition(One->FloorAt), Dt, 3.); }
	const double Look = Stage == 800 || Stage == 801 || Stage == 804 || Stage == 805 ? Middle : 0.;
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, Look, Id=Stage, Aside=Aside, One=Heads[0], Two=Heads[1]](ACameraActor& Lens, ASpaceCharacter&)
	{
		if (Nears(Id))
		{
			const FVector From = Frame.TransformPosition(FVector(1000., 0., 165.)), To = Frame.TransformPosition(FVector(0., 0., 95.));
			Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(To-From, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(OneComes() ? 40.f : 24.f);
			return;
		}
		if (Id == 803 && TwoFaces())
		{
			const FVector From = Frame.TransformPosition(FVector(150.+Aside.X, Aside.Y, Aside.Z+2.)), To = Frame.TransformPosition(FVector(Aside.X, Aside.Y, Aside.Z-3.));
			if (!One.IsZero() && !Two.IsZero())
			{
				// (The nearer of the two stands further out in the picture: the lens looks half way between the two angles, not at half way between the heads.)
				const auto At = [&Aside](const FVector& Head) { return FMath::Atan2(Head.Y-Aside.Y, FMath::Max(60., 150.+Aside.X-Head.X)); };
				const double A = At(One), B = At(Two), Mid = .5*(A+B), Spread = FMath::RadiansToDegrees(FMath::Abs(A-B));
				const FVector Look = Frame.TransformVectorNoScale(FVector(-FMath::Cos(Mid), FMath::Sin(Mid), -.033));
				Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Look, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
				Lens.GetCameraComponent()->SetFieldOfView(static_cast<float>(FMath::Clamp(Spread+20., 42., 64.)));
				return;
			}
			Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(To-From, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(42.f);
			return;
		}
		if (Id == 803 && Close())
		{
			const FVector From = Frame.TransformPosition(FVector(200.+Aside.X, 24.+Aside.Y, 158.)), To = Frame.TransformPosition(FVector(Aside.X, Aside.Y, 132.));
			Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(To-From, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(46.f);
			return;
		}
		const bool bRow = Id == 803 && InRow();
		const FVector Pivot(0., Look, 88.), Eye(bRow ? 760. : Id == 803 ? 380. : Id >= 806 ? 560. : 400., Look+(bRow ? 0. : Id == 803 ? 90. : Id >= 806 ? 150. : 0.), Id >= 806 ? 150. : 112.);
		const FVector At = Frame.TransformPosition(Eye);
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Frame.TransformPosition(Pivot)-At, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(62.f);
	});
}

void FSpaceBodyTake::Talks(const double Time, const double Dt, const double Duration)
{
	ASpaceNpc* Who[3] = {Company[0].Who.Get(), Company[1].Who.Get(), Company[2].Who.Get()};
	if (!Who[0] || !Who[1] || !Who[2]) { return; }
	Aside = Base.InverseTransformPosition((Who[0]->TalkPoint()+Who[1]->TalkPoint())*.5);
	for (int32 I = 0; I < 2; ++I) { Heads[I] = Base.InverseTransformPosition(Who[I]->TalkPoint()); }
	const bool bTalk = !FaceActs() && Time > .5*Duration && Time < .8*Duration;
	if (bTalk && !Who[0]->StreetPeer.IsValid())
	{
		for (int32 I = 0; I < 3; ++I) { Who[I]->StreetPeer = Who[I < 2 ? 2 : 0]; Who[I]->ReplyLength = Who[I]->ReplyElapsed = Who[I]->ListenerResponse = 0.f; Who[I]->ReplyMood = ESpaceConversationMood::Neutral; }
		SayAt = Time+.9; Said = 0;
	}
	if (!bTalk && Who[0]->StreetPeer.IsValid()) { for (ASpaceNpc* One : Who) { One->EndStreetTalk(); } }
	if (bTalk)
	{
		static const struct { int32 By; const TCHAR* Words; bool bAsks; } Lines[] = {
			{2, TEXT("Morning, you two. Have you been waiting long?"), true}, {0, TEXT("Since first light. The mail boat was meant to be here an hour ago."), false},
			{1, TEXT("They always say an hour. Bring a chair, that is what I tell people."), false}, {2, TEXT("And what are you waiting for?"), true},
			{1, TEXT("A pump for the lower well. The old one gave up on Tuesday."), false}, {0, TEXT("I am here for my brother. Nine months out on the survey ships."), false},
			{2, TEXT("Then I hope the pump is on board, and your brother too."), false}, {0, TEXT("So do I. So do we all."), false}};
		for (ASpaceNpc* One : Who) { One->ReplyElapsed += static_cast<float>(Dt); }
		if (Time >= SayAt && Said < UE_ARRAY_COUNT(Lines)) { SayAt = Time+Who[Lines[Said].By]->PlayStreetLine(Lines[Said].Words, Lines[Said].bAsks)+.45; ++Said; }
	}
	// (Said every five seconds, so that nobody has to trust that what is compared really runs.)
	if (Time > 0. && (Told -= Dt) <= 0.)
	{
		Told = 5.;
		for (int32 I = 0; I < 2; ++I)
		{
			const USpaceAnimInstance* Pose = ::Cast<USpaceAnimInstance>(Who[I]->BodyMesh()->GetAnimInstance());
			int32 Wait = INDEX_NONE; float At = 0.f; const float Share = Pose ? Pose->WaitShown(Wait, At) : 0.f;
			const UAnimSequence* Clip = SpaceWaits::Clip(Wait);
			UE_LOG(LogTemp, Display, TEXT("[faces] %.0f s of %.0f: %s, nature %d, mood %d, in a talk %d, speaks %d, stands in %s at %.1f s (share %.2f)"), Time, Duration, static_cast<int32>(Who[I]->RoutineProfile.Personality.BaselineMood) == 1 ? TEXT("the cheerful one") : TEXT("the other"),
				static_cast<int32>(Who[I]->RoutineProfile.Personality.BaselineMood), Pose ? static_cast<int32>(Pose->Bridge.Mood) : -1, Pose ? int32(Pose->Bridge.bInStreetTalk) : -1, Pose ? int32(Pose->Bridge.bIsSpeaking) : -1, Clip ? *Clip->GetName() : TEXT("the everyday stand"), At, Share);
		}
	}
}

bool FSpaceBodyTake::Finish(FString& Note) const
{
	Note = FString::Printf(TEXT("people=%d rows=%d stops=%d"), Company.Num(), Rows, Stops);
	return Rows > 200 && (Stage == 803 || Stops >= 2);
}
