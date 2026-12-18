#include "SpaceFieldTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceReceiver.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

void FSpaceFieldTake::Begin(ASpaceGameMode& Realm, ASpaceCharacter& Walker, int32 Id)
{
	*this = {};
	Case = Id;
	Walker.StowReceiver();
	Walker.StowDrink();
	Walker.Script = ASpaceCharacter::FCommands();
	Before = Realm.Surveys().Count();
	if (Id == 278) { Walker.SetFirstPerson(false); }
}

void FSpaceFieldTake::MeasureGrip(const ASpaceCharacter& Walker)
{
	if (!Walker.IsSurveying() || !Walker.Scanner || !Walker.Scanner->IsVisible() ||
		Walker.Receiver->Raise < .995 || Walker.bThirdPerson) { return; }
	const auto* Person = Walker.GetMesh();
	const FTransform Frame = Walker.Scanner->GetComponentTransform();
	for (const bool Right : {false,true})
	{
		const FName Joint(Right ? TEXT("middle_03_r") : TEXT("middle_03_l"));
		if (!Person || Person->GetBoneIndex(Joint) == INDEX_NONE) { return; }
		const FVector Digit = Frame.InverseTransformPosition(Person->GetSocketLocation(Joint));
		const double Radius = FVector2D(Digit.X-(Right?15.25:-15.25),Digit.Z+1.4).Size();
		WorstGrip = FMath::Max(WorstGrip,FMath::Abs(Radius-2.34));
	}
	auto* PC = Cast<APlayerController>(Walker.GetController());
	if (!PC || !PC->PlayerCameraManager || PC->GetViewTarget() != &Walker) { return; }
	const auto* Eye = PC->PlayerCameraManager.Get();
	const auto View = Eye->GetCameraRotation().Quaternion();
	const double Slope = FMath::Tan(FMath::DegreesToRadians(.5*Eye->GetFOVAngle()));
	for (double X : {-8.5,8.5})
	{
		for (double Y : {-5.1,5.1})
		{
			const auto World = Frame.TransformPosition(FVector(X,Y,0.));
			const auto Ray = View.UnrotateVector(World-Eye->GetCameraLocation());
			const double Width = FMath::Max(1.,Ray.X*Slope);
			WorstView = FMath::Max(WorstView,FMath::Max(FMath::Abs(Ray.Y/Width),FMath::Abs(Ray.Z/Width)*16./9.));
		}
	}
	++Samples;
}

void FSpaceFieldTake::CheckScanner(ASpaceCharacter& Walker, ACameraActor& Camera, bool& External,
	const FString& Folder, double Dt)
{
	ASpaceCharacter::FCommands Input;
	const auto Still = [&](const TCHAR* Name)
	{
		if (bTaken || FScreenshotRequest::IsScreenshotRequested()) { return; }
		FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,Name),true,false);
		bTaken = true;
	};
	if (Case==278)
	{
		const FVector Up = Walker.GetActorUpVector(), Eye = Walker.InteractionHeadCm();
		const FVector Front = Walker.GetActorForwardVector(), Right = Walker.GetActorRightVector();
		const FVector At = Eye + Front*118. + Right*127. + Up*9.;
		Camera.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Eye + Front*13. - Up*27. - At,Up).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(51.f);
		if (!External)
		{
			if (auto* PC = Cast<APlayerController>(Walker.GetController())) { PC->SetViewTarget(&Camera); }
			External = true;
		}
	}
	// Sample the actual posed bones through the lift and return. Both
	// wrists must stay on the handles for every visible frame.
	const auto* Device = Walker.Receiver.Get();
	const auto* Mesh = Walker.GetMesh();
	const bool Shown = Walker.Scanner && Walker.Scanner->IsVisible();
	if (Device && Mesh && Shown)
	{
		const auto Frame = Walker.Scanner->GetComponentTransform();
		const auto Point = [Mesh,&Frame](const TCHAR* Name)
		{
			return Frame.InverseTransformPosition(Mesh->GetSocketLocation(FName(Name)));
		};
		for (const bool Right : {false,true})
		{
			const FVector W = Point(Right ? TEXT("hand_r") : TEXT("hand_l"));
			const FVector M = Point(Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
			const double S = Right ? 1. : -1.;
			const double Scale = FMath::Clamp(FVector::Dist(W,M)/8.604,.88,1.13);
			const FVector Target = FVector(15.25*S,0.,-1.4) + FVector(6.142*S,1.683,4.894)*Scale;
			WorstWrist = FMath::Max(WorstWrist,FVector::Dist(Target,W));
		}
		++Visible;
		if (!Walker.IsSurveying()) { Lowering=true; }
		else
		{
			MeasureGrip(Walker);
			High |= Walker.LookPitchRad()>1.18;
			Low |= Walker.LookPitchRad()<-1.18;
			const bool Dial = Device->Lift.Dial()>.95;
			const bool Push = Device->Lift.Press()>.95 && Device->Lift.Dial()<.02;
			if (Dial || Push)
			{
				const FVector Target = Dial ? FVector(12.54,-.31,2.12) : FVector(13.11,-3.36,1.43);
				WorstThumb = FMath::Max(WorstThumb,FVector::Distance(Point(TEXT("thumb_03_r")),Target));
				if (Dial) { ++DialFrames; }
				else { ++KeyFrames; }
			}
			if (Case==277 && Dial) { Still(TEXT("scanner_dial.png")); }
			if (Case==276 && High) { Still(TEXT("scanner_high.png")); }
		}
		if (Case==278 && !Walker.IsSurveying() && Device->Raise<.75) { Still(TEXT("scanner_lower.png")); }
		if (Holstered && Walker.IsSurveying() && Device->Raise>.99) { Reopened=true; }
	}
	if (Visible && !Walker.IsSurveying() && !Shown) { Holstered=true; }
	double Aim = -.42;
	if (Case==276)
	{
		Aim = Clock < 1.3 ? -1.36 : Clock < 4.45 ? 1.36 : -.18;
	}
	if (Case==278)
	{
		constexpr double Times[] = {.23,1.08,1.26,2.13,3.03};
		if (Step<UE_ARRAY_COUNT(Times) && Clock>Times[Step]) { Input.bToggleReceiver=true; ++Step; }
	}
	else if (Case==279)
	{
		Input.Forward = Clock<3.8 ? .65 : 0.;
		Input.YawRad = .23*Dt;
		if (Step==0 && Clock>.23) { Input.bToggleReceiver=true; ++Step; }
		else if (Step==1 && Clock>1.65) { Input.bJump=true; ++Step; }
		else if (Step==2 && Clock>2.92) { Input.bToggleReceiver=true; ++Step; }
	}
	else
	{
		if (!Step && Clock>.23) { Input.bToggleReceiver=true; ++Step; }
		if (Case==277)
		{
			Input.bFire = (Clock>.88 && Clock<1.64) || (Clock>2.8 && Clock<3.11) || Clock>3.52;
			if (Step==1 && Clock>1.95) { Input.bReload=true; ++Step; }
		}
	}
	const double Rate = Case==276 && Clock>1.3 ? 1.035 : 1.8;
	Input.PitchRad = FMath::Clamp(Aim-Walker.LookPitchRad(),-Rate*Dt,Rate*Dt);
	Walker.Script = Input;
	if (Clock>(Case==276 ? 6.35 : 4.19))
	{
		bChecked = Walker.IsSurveying() && Shown && Device && Device->Raise>.995;
		if (Case==276) { bChecked &= High && Low; }
		if (Case==277) { bChecked &= KeyFrames>=4 && DialFrames>=1 && WorstThumb<1.5; }
		if (Case==278) { bChecked &= Lowering && Holstered && Reopened; }
		if (Case==279) { bChecked &= !Lowering && Holstered && Reopened; }
		bFinished = true;
		Walker.Script = ASpaceCharacter::FCommands();
	}
}

void FSpaceFieldTake::Tick(ASpaceGameMode& Realm, ASpaceCharacter& Walker, ASpaceSite& Site,
	ACameraActor& Camera, bool& External, const FString& Folder, double Dt)
{
	ASpaceCharacter::FCommands Input;
	Walker.Script = Input;
	if (Done()) { return; }
	Clock += Dt;
	if (Case>=276) { CheckScanner(Walker,Camera,External,Folder,Dt); return; }
	const auto Next = [this]() { ++Step; Clock = 0.; bTaken = false; };
	const auto Still = [&](const TCHAR* Name)
	{
		if (bTaken || FScreenshotRequest::IsScreenshotRequested()) { return; }
		FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,Name),true,false);
		bTaken = true;
	};
	auto& Book = Realm.Surveys();
	const bool bShip = Case == 154;
	const bool bSale = Case == 155;
	if (Step <= 3)
	{
		const double Pitch = bShip ? .025 : -.418;
		Input.PitchRad = FMath::Clamp(Pitch-Walker.LookPitchRad(),-2.5*Dt,2.5*Dt);
		if (Step > 0 && Clock > .54) { MeasureGrip(Walker); }
	}
	if (Step == 0)
	{
		if (Clock > .43)
		{
			Input.bToggleReceiver = true;
			Next();
		}
	}
	else if (Step == 1)
	{
		Input.bFire = Clock > .40;
		if (Walker.SurveyProgress() > .48 && Walker.SurveyProgress() < .90 && Case == 152)
		{
			Still(TEXT("field_01_sample.png"));
		}
		if (Walker.SurveyProgress() >= 1.)
		{
			const auto& Target = Walker.Receiver->Target;
			Subject = Target.Title;
			if (bShip)
			{
				if (Target.Kind != FSpaceReceiver::EKind::Panel) { Failure = TEXT("missed service panel"); }
			}
			else
			{
				const auto* Row = Book.Find(Target.Reading);
				if (Target.Kind != FSpaceReceiver::EKind::Ground || !Row) { Failure = TEXT("no ground reading"); }
				if (Case == 152 && Book.Count() != Before+1) { Failure = TEXT("first sample not logged"); }
			}
			Logged = Book.Count();
			SpaceSurvey::FBook Copy;
			Copy.Load(Book.Save());
			bSaved = Copy.Count() == Book.Count() && Copy.Due() == Book.Due();
			const int32 Pay = Copy.File();
			Copy.Load(Copy.Save());
			bSaved &= Pay == Book.Due() && Copy.File() == 0 && Copy.Count() == Logged;
			Input.bFire = false;
			Next();
		}
		else if (Clock > 4.8) { Failure = TEXT("cannot acquire ") + Walker.ScannerStatus(); }
	}
	else if (Step == 2)
	{
		if (Case == 152)
		{
			// A second uninterrupted press on the same patch must not pay.
			Input.bFire = Clock > .25;
			if (Input.bFire && Walker.SurveyProgress() >= 1.) { bChecked = Logged==Book.Count(); bFinished = true; }
		}
		else if (Case == 153)
		{
			Input.bReload = true;
			Next();
		}
		else if (bShip)
		{
			if (Clock > .65) { bChecked = Book.Count()==Before; bFinished = true; }
		}
		else if (bSale && Clock > .63)
		{
			Due = Book.Due();
			Credit = Realm.Books().Credits();
			FVector Floor;
			for (AActor* Actor : Site.Folk())
			{
				auto* Local = Cast<ASpaceNpc>(Actor);
				if (!Local || Local->Trade() != TEXT("trader") || !Local->CanConverse() ||
					!Local->FindTalkApproach(&Walker,Floor)) { continue; }
				Clerk = Local;
				break;
			}
			if (!Clerk.IsValid() || Due <= 0) { Failure = TEXT("no survey desk or payment"); return; }
			Input.bToggleReceiver = true;
			Walker.PlaceOnFloor(Realm.World(),Floor,(Clerk->FloorPoint()-Floor).GetSafeNormal());
			Next();
		}
	}
	else if (Case == 153)
	{
		if (Step == 3 && Clock > .51) { Input.bReload = true; Next(); }
		else if (Step == 4 && Clock > .71)
		{
			Still(TEXT("field_02_ledger.png"));
			bChecked = Walker.IsSurveying() && Walker.Receiver->Leaf == 1;
			Next();
		}
		else if (Step == 5 && Clock > .12)
		{
			Walker.SetFirstPerson(false);
			const FVector Up = Walker.GetActorUpVector();
			const FVector Fwd = Walker.GetActorForwardVector();
			const FVector Face = Walker.GetMesh()->GetSocketLocation(TEXT("head"));
			const FVector Eye = Face + Up*10. + Fwd.RotateAngleAxis(49.,Up)*139.;
			const FVector Aim = Face + Fwd*16. - Up*21.;
			Camera.SetActorLocationAndRotation(Eye,FRotationMatrix::MakeFromXZ(Aim-Eye,Up).ToQuat());
			Camera.GetCameraComponent()->SetFieldOfView(56.f);
			if (auto* PC = Cast<APlayerController>(Walker.GetController())) { PC->SetViewTarget(&Camera); }
			External = true;
			Next();
		}
		else if (Step == 6 && Clock > .90) { bFinished = true; }
	}
	else if (bSale)
	{
		auto* Person = Clerk.Get();
		if (!Person) { Failure = TEXT("trader left"); return; }
		if (Step == 3)
		{
			const auto To = (Person->TalkPoint()-Walker.InteractionHeadCm()).GetSafeNormal();
			const FVector Up = Walker.GetActorUpVector();
			const FVector Front = FVector::VectorPlaneProject(Walker.LookDirection(),Up).GetSafeNormal();
			const double Angle = FMath::Atan2(To.Dot(Up.Cross(Front)),To.Dot(Front));
			Input.YawRad = FMath::Clamp(Angle,-Dt*2.,Dt*2.);
			Input.PitchRad = FMath::Clamp(FMath::Asin(To.Dot(Up))-Walker.LookPitchRad(),-Dt*2.,Dt*2.);
			if (Clock > .62 && Walker.IsFocusingOn(Person) && !Walker.IsSurveying())
			{
				Input.bUse = true;
				Next();
			}
		}
		else if (Step == 4 && Clock > .42)
		{
			if (Realm.Menu().Find(TEXT("Can you file my field")))
			{
				Realm.Menu().Pick();
				bChecked = Realm.Books().Credits() == Credit + Due && Book.Due() == 0 && Book.Count() == Logged;
				Next();
			}
			else { Failure = TEXT("no filing option"); }
		}
		else if (Step == 5 && Clock > 1.43)
		{
			bChecked &= !Realm.Menu().Find(TEXT("Can you file my field"));
			Still(TEXT("field_03_paid.png"));
			Next();
		}
		else if (Step == 6 && Clock > .27)
		{
			if (!Realm.Menu().Find(TEXT("Does the survey office"))) { Failure = TEXT("missing survey help"); return; }
			Realm.Menu().Pick();
			Next();
		}
		else if (Step == 7 && Clock > 1.65)
		{
			if (!Realm.Menu().Find(TEXT("Where should I start"))) { Failure = TEXT("no bearing offer"); return; }
			Realm.Menu().Pick();
			Next();
		}
		else if (Step == 8 && Clock > 1.2)
		{
			if (!Book.Lead()) { Failure = TEXT("no terrain bearing"); return; }
			SpaceSurvey::FBook Copy;
			Copy.Load(Book.Save());
			bSaved &= Copy.Lead() && Copy.Lead()->Biome == Book.Lead()->Biome
				&& Copy.Lead()->PositionM.Equals(Book.Lead()->PositionM,.001)
				&& Copy.Due() == 0 && Copy.Count() == Logged;
			bChecked &= Copy.Add(Book.Lead().GetValue()) > 0 && !Copy.Lead() && Copy.Count() == Logged+1;
			bFinished = true;
		}
	}
	if (Clock > 5.5) { Failure = TEXT("fieldwork timeout"); }
	Walker.Script = Input;
}

bool FSpaceFieldTake::Report(FString& Note) const
{
	if (Case>=276)
	{
		const bool Pass = bFinished && bChecked && Visible>=12 && WorstWrist<=2.3 &&
			(Case==278 || (Samples>=8 && WorstGrip<=2.3 && WorstView<1.02));
		Note = FString::Printf(TEXT("scanner=%d visible=%d wrists=%.2fcm thumb=%.2fcm press=%d dial=%d ")
			TEXT("grip=%.2fcm screen=%.2f pitch=%d/%d return=%d/%d/%d"),Pass,Visible,WorstWrist,WorstThumb,
			KeyFrames,DialFrames,WorstGrip,WorstView,High,Low,Lowering,Holstered,Reopened);
		return Pass;
	}
	Note = FString::Printf(TEXT("%s step=%d %d->%d filed=%d saved=%d action=%d samples=%d grip=%.2fcm screen=%.2f %s"),
		*Subject,Step,Before,Logged,Due,bSaved,bChecked,Samples,WorstGrip,WorstView,*Failure);
	return bFinished && Failure.IsEmpty() && bChecked && bSaved && Samples >= 8 && WorstGrip <= 2.3 && WorstView < .99;
}
