#include "SpaceStreetTake.h"

#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "SpaceGameMode.h"
#include "SpaceCharacter.h"
#include "SpaceAnimInstance.h"
#include "SpaceSite.h"
#include "SpaceStreetStories.h"
#include "SpaceStreetTalk.h"

bool FSpaceStreetTake::Begin(ASpaceGameMode& Realm, ASpaceSite& Place, int32 Scenario, FVector& Floor, FVector& Heading)
{
	*this = {};
	if (Realm.StreetTalk) { Realm.StreetTalk->End(false); }
	Realm.StreetTalk = MakeShared<FSpaceStreetTalk>();
	bWaitForEnd = Scenario == 147;
	Side = bWaitForEnd ? 1 : 0;
	Choice = bWaitForEnd ? 0 : 1;
	const auto& Posts = Place.PeopleSpots();
	const FVector Up = Place.GetActorUpVector();
	for (int32 I = 0; I < Posts.Num(); ++I)
	{
		if (!Posts[I].bSocial) { continue; }
		for (int32 J = I+1; J < Posts.Num(); ++J)
		{
			if (!Posts[J].bSocial) { continue; }
			const FVector Across = Posts[J].AtCm - Posts[I].AtCm;
			if (Across.Size() > 250.) { continue; }
			const FVector Centre = (Posts[I].AtCm+Posts[J].AtCm)*.5;
			FVector Out = Up.Cross(Across).GetSafeNormal();
			if (Out.Dot(Posts[I].Facing+Posts[J].Facing) < 0.) { Out = -Out; }
			FCollisionQueryParams Test(TEXT("StreetApproach"), true, Realm.PlayerCharacter());
			for (const double Y : {1.,-1.})
			{
				const FVector Candidate = Centre + Out*Y*205.;
				FHitResult Hit;
				if (!Place.GetWorld()->LineTraceSingleByChannel(Hit, Candidate+Up*92., Candidate-Up*70., ECC_Visibility, Test)
					|| Up.Dot(Hit.ImpactNormal) < .8 || FMath::Abs(Up.Dot(Hit.ImpactPoint-Candidate)) > 32.) { continue; }
				if (Place.GetWorld()->SweepTestByChannel(Hit.ImpactPoint+Up*47., Hit.ImpactPoint+Up*155.,
					FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(27.f), Test)) { continue; }
				Floor = Hit.ImpactPoint;
				Heading = -Out*Y;
				return true;
			}
		}
	}
	return false;
}

void FSpaceStreetTake::Visit(ASpaceGameMode& Realm, ASpaceCharacter& Guest, const double Dt)
{
	ASpaceCharacter::FCommands Cmd;
	Guest.Script = Cmd;
	if (Done()) { return; }
	Time += Dt;
	auto& Menu = Realm.Menu();
	auto& Scene = *Realm.StreetTalk;
	if (Stage == 0)
	{
		if (Scene.Active())
		{
			if (Topic != INDEX_NONE && Topic != Scene.Topic) { Error = TEXT("pair changed"); return; }
			Topic = Scene.Topic;
			int32 Watched = 0;
			for (int32 I = 0; I < 2; ++I)
			{
				Pair[I] = Scene.Pair[I];
				const auto* Person = Pair[I].Get();
				const auto* Body = Person ? Person->BodyMesh() : nullptr;
				const auto* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
				const auto* Other = Scene.Pair[1-I].Get();
				if (!Pose || !Other || !Pose->Bridge.bInStreetTalk) { continue; }
				if (Pose->Bridge.bHasLookAtTarget &&
					FVector::Dist(Pose->Bridge.LookAtWorldCm,Other->TalkPoint()) < 20.) { ++Watched; }
				Jaw[I] = FMath::Max(Jaw[I], Pose->Bridge.Articulation.X);
				if (Person->HasTimedVoice() && Pose->Bridge.bIsSpeaking) { Voiced |= 1<<I; }
			}
			if (Watched == 2) { Mutual += Dt; }
			Turns = FMath::Max(Turns, Scene.Turn.Line+1);
			if (!bWaitForEnd && Scene.Turn.Line == 2 && Scene.Turn.Elapsed > .42) { Stage = 1; }
		}
		else if (Turns >= 4 && bWaitForEnd) { Stage = 1; }
		if (Time > 20.) { Error = TEXT("no complete exchange"); }
		return;
	}

	ASpaceNpc* Peer = Pair[Side].Get();
	auto* Backed = Pair[Choice].Get();
	auto* Card = Backed ? Realm.Politics().Person(Backed->Person()) : nullptr;
	if (!Peer || !Card) { Error = TEXT("untracked pair"); return; }
	if (Stage == 1)
	{
		FocusTime += Dt;
		const FVector Up = Guest.GetActorUpVector();
		const auto Forward = FVector::VectorPlaneProject(Guest.LookDirection(),Up).GetSafeNormal();
		const FVector Look = (Peer->TalkPoint()-Guest.InteractionHeadCm()).GetSafeNormal();
		const double Yaw = FMath::Atan2(Look.Dot(Up.Cross(Forward)), Look.Dot(Forward));
		Cmd.YawRad = FMath::Clamp(Yaw,-3.*Dt,3.*Dt);
		Cmd.PitchRad = FMath::Clamp(FMath::Asin(FMath::Clamp(Look.Dot(Up),-1.,1.))-Guest.LookPitchRad(),-2.*Dt,2.*Dt);
		if (Guest.IsFocusingOn(Peer) && FMath::Abs(Yaw) < .06)
		{
			Cmd.bUse = true;
			Stage = 2;
			Time = 0.;
		}
		else if (FocusTime > 3.) { Error = TEXT("out of reach"); }
		Guest.Script = Cmd;
		return;
	}
	if (Time < .9) { return; }
	if (!Menu.IsOpen() || Realm.Dialogue.Speaker.Get() != Peer || Scene.Active())
	{
		Error = TEXT("interaction did not interrupt");
		return;
	}
	const auto& Story = SpaceStreet::Stories[Topic];
	if (Stage == 2)
	{
		if (!Menu.Find(Story.Question)) { Error = TEXT("lost invitation"); return; }
		Menu.Pick();
		Stage = 3;
	}
	else if (Stage == 3)
	{
		if (Realm.Dialogue.Line != Story.Invitation || !Menu.Find(Story.Votes[Choice].Choice))
		{
			Error = TEXT("lost choices");
			return;
		}
		SavedRegard = Card->Regard;
		Menu.Pick();
		Stage = 4;
	}
	else if (Stage == 4)
	{
		NewRegard = Card->Regard;
		if (Realm.Dialogue.Line != Story.Votes[Choice].Replies[Side] || !Peer->HasTimedVoice())
		{
			Error = TEXT("wrong response");
			return;
		}
		Stage = 5;
	}
	Time = 0.;
}

bool FSpaceStreetTake::Report(ASpaceGameMode& Realm, FString& Note) const
{
	// Test a complete politics snapshot in isolation. No player save slot
	// is ever read, overwritten or loaded into the running world.
	int32 Remembered = 0;
	bool bNoRepeat = false;
	if (Stage == 5 && Pair[0].IsValid() && Pair[1].IsValid())
	{
		auto Clone = MakeUnique<FSpaceFactions>();
		Clone->Load(Realm.Politics().Save());
		for (const auto& Weak : Pair)
		{
			const auto* Before = Realm.Politics().Person(Weak.Get()->Person());
			if (!Before) { continue; }
			for (const auto& After : Clone->People())
			{
				if (Before->Place == After.Place && Before->Spot == After.Spot &&
					After.Regard == Before->Regard && After.StreetDay == Realm.Books().Day() &&
					After.StreetResult == Topic*2+Choice) { ++Remembered; break; }
			}
		}
		bNoRepeat = !Realm.Politics().JoinDebate(Pair[Choice]->Person(), Pair[1-Choice]->Person(),
			Topic, Choice, Realm.Books().Day());
	}
	Note = FString::Printf(TEXT("topic=%d step=%d turns=%d voice=%d jaw=%.2f/%.2f look=%.2fs regard=%+d saved=%d repeat_blocked=%d %s"),
		Topic, Stage, Turns, Voiced, Jaw[0], Jaw[1], Mutual, NewRegard-SavedRegard, Remembered, bNoRepeat?1:0, *Error);
	return Stage == 5 && Voiced == 3 && FMath::Min(Jaw[0],Jaw[1]) > .15f && Mutual >= .65 &&
		NewRegard == SavedRegard+2 && Remembered == 2 && bNoRepeat;
}

