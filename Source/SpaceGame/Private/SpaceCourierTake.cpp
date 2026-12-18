#include "SpaceCourierTake.h"
#include "SpaceGameMode.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "Components/CapsuleComponent.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

void FSpaceCourierTake::Start(ASpaceNpc* From)
{
	*this = FSpaceCourierTake{};
	Contact = From;
}

void FSpaceCourierTake::Visit(ASpaceGameMode& Realm, ASpaceCharacter& Walker, const FString& Folder, double Dt)
{
	ASpaceCharacter::FCommands Command;
	Walker.Script = Command;
	if (Finished()) { return; }
	Age += Dt;
	auto& Menu = Realm.Menu();
	auto& Politics = Realm.Politics();
	ASpaceNpc* Person = Contact.Get();
	auto Fail = [this](const TCHAR* Why)
	{
		Error = Why;
		Step = EStep::Failed;
	};
	if (!Person || !Person->CanConverse()) { Fail(TEXT("contact left")); return; }
	if (Step == EStep::Ask || Step == EStep::Accept || Step == EStep::Deliver)
	{
		if (!Menu.IsOpen() || !Person->InDialogue())
		{
			if (Age > 1.5) { Fail(TEXT("lost the talk prompt")); }
			return;
		}
		if (Age < .55) { return; }
		Age = 0.;
		if (Step == EStep::Ask && Menu.Find(TEXT("Need a hand")))
		{
			Menu.Pick();
			Step = EStep::Accept;
		}
		else if (Step == EStep::Accept && Menu.Find(TEXT("I'll take it")))
		{
			Credits = Realm.Books().Credits();
			Menu.Pick();
			Step = EStep::Leave;
		}
		else if (Step == EStep::Deliver && Politics.LetterRecipient() == Politics.Person(Person->Person()))
		{
			Menu.PickResponse(0);
			if (!Politics.LetterRecipient() && Realm.Books().Credits() == Credits + FSpaceFactions::LetterPay)
			{
				Step = EStep::Paid;
			}
			else { Fail(TEXT("incorrect receipt")); }
		}
		else { Fail(TEXT("option missing")); }
		return;
	}
	const FVector Up = Walker.GetActorUpVector();
	const FVector Feet = Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (Step == EStep::Leave)
	{
		if (Age <= .8) { return; }
		if (!Politics.LetterRecipient() || !Realm.LocalGuide.IsValid()) { Fail(TEXT("no delivery details")); return; }
		Menu.Close();
		Contact = Realm.LocalGuide;
		Step = EStep::Walk;
		Age = 0.;
		Checkpoint = LastFeet = Feet;
		return;
	}

	const bool bGoing = Step == EStep::Walk;
	const FVector ToFace = Person->TalkPoint() - Walker.InteractionHeadCm();
	const bool bClear = Person->ClearToSpeak(Walker,Walker.InteractionHeadCm());
	const double Close = ToFace.Size();
	const FVector Forward = FVector::VectorPlaneProject(Walker.LookDirection(), Up).GetSafeNormal();
	const FVector Right = Up.Cross(Forward);
	FVector Ray = ToFace;
	double ToTurn = Close;
	const bool bApproach = Close > 237. || !bClear;
	const auto& Guide = Realm.GuidePath;
	const bool bValid = Guide.Destination.Get() == Person && !Guide.Steps.IsEmpty();
	if (bValid && bApproach)
	{
		const FVector NextStep = Guide.Steps[0] - Feet;
		if (NextStep.SizeSquared() > 16.*16.)
		{
			ToTurn = NextStep.Size();
			Ray = NextStep;
		}
	}
	if (bGoing)
	{
		auto LocalPosition = [Person](const FVector& Point)
		{
			return Person->BelongsTo()->GetActorTransform().InverseTransformPosition(Point) * .01;
		};
		const double Stride = FVector::Dist(Feet, LastFeet);
		DistanceCm += Stride;
		LargestStepCm = FMath::Max(LargestStepCm, Stride);
		LastFeet = Feet;
		if (bValid)
		{
			bOnPath = true;
			const FVector Goal = Guide.Steps[0];
			if (Turns == 0 || FVector::Dist(Goal, LastTurn) > 100.)
			{
				LastTurn = Goal;
				++Turns;
				UE_LOG(LogTemp, Display, TEXT("[courier] turn=%d at=%s next=%s remaining=%.1fm"), Turns,
					*LocalPosition(Feet).ToString(), *LocalPosition(Goal).ToString(), Guide.RemainingM);
			}
			if (Age > 1.3 && !bSavedTurn && !FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder, TEXT("courier_turn.png")), true, false);
				bSavedTurn = true;
			}
		}
		else if (Close > 235.) { MissingGuide += Dt; }
		if (FVector::Dist(Feet, Checkpoint) > 62.) { Stationary = 0.; Checkpoint = Feet; }
		else { Stationary += Dt; }
		if (Stationary > 3.6 || MissingGuide > 2.5)
		{
			UE_LOG(LogTemp, Display, TEXT("[courier] blocked at=%s last=%s contact=%s"),
				*LocalPosition(Feet).ToString(), *LocalPosition(LastTurn).ToString(),
				*LocalPosition(Person->FloorPoint()).ToString());
			Fail(Stationary > 3.6 ? TEXT("blocked") : TEXT("route unavailable"));
			return;
		}
	}
	const double Yaw = FMath::Atan2(Ray.Dot(Right), Ray.Dot(Forward));
	const double Pitch = Close < 250. ? FMath::Asin(FMath::Clamp(ToFace.GetSafeNormal().Dot(Up), -1., 1.)) : -.08;
	Command.YawRad = FMath::Clamp(Yaw, -3.8 * Dt, 3.8 * Dt);
	Command.PitchRad = FMath::Clamp(Pitch - Walker.LookPitchRad(), -2. * Dt, 2. * Dt);
	if (Age > (bGoing ? .35 : 1.1) && Close < 247. && Walker.IsFocusingOn(Person)
		&& FMath::Abs(Yaw) < .12 && Person->HasAppearance() && !Person->HasDistantBody())
	{
		Command.bUse = true;
		Step = bGoing ? EStep::Deliver : EStep::Ask;
		Age = 0.;
	}
	else if (((bGoing && Close > 132.) || bApproach) && (bValid || bClear)
		&& FMath::Abs(Yaw) < .48 && Age > .32 && (bGoing || Age < 11.))
	{
		Command.bWalk = ToTurn < 230. || Close < 330.;
		Command.Forward = 1.;
	}
	else if (!bGoing && Age >= 11.)
	{
		UE_LOG(LogTemp,Display,TEXT("[courier] sender distance=%.1f visible=%d guide=%d heading=%.3f steps=%d focus=%s"),
			Close,bClear,bValid,Yaw,Guide.Steps.Num(),*GetNameSafe(Walker.FocusTarget()));
		Fail(TEXT("sender out of reach"));
	}
	Walker.Script = Command;
}

bool FSpaceCourierTake::Report(FString& Note) const
{
	Note = FString::Printf(TEXT("stage=%d turns=%d distance=%.1fm max=%.1fcm unguided=%.2fs %s"), int32(Step),
		Turns, DistanceCm * .01, LargestStepCm, MissingGuide, *Error);
	return Step == EStep::Paid && bOnPath && DistanceCm > 300. && LargestStepCm < 158. && MissingGuide < 1.5;
}
