#include "SpaceFerryTake.h"

#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceScenicFerry.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace FerryTake
{
	static FVector Position(const FTransform& Base,double X,double Y,double Z=0.)
	{
		return Base.TransformPositionNoScale(FVector(X,-Y,Z)*100.);
	}

	static FVector Aim(const FTransform& Base,double X,double Y,double Z=0.)
	{
		return Base.TransformVectorNoScale(FVector(X,-Y,Z)).GetSafeNormal();
	}

	static FVector Feet(const ASpaceCharacter& Walker)
	{
		return Walker.GetActorLocation()-Walker.GetActorUpVector()*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	static void Still(const FString& Directory, const TCHAR* Name, bool& Done)
	{
		if (Done || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Directory,true);
		FScreenshotRequest::RequestScreenshot(Directory / Name, false, false);
		Done = true;
	}
}

bool FSpaceFerryTake::Begin(int32 Scenario, ASpaceSite& Town, FVector& Start, FVector& Facing, FString& Note)
{
	using namespace FerryTake;
	*this = FSpaceFerryTake();
	Id = Scenario;
	Site = &Town;
	const auto* Boat = Town.ScenicFerry();
	if (!Boat) { Note = TEXT("Missing passenger service"); return false; }
	From = Scenario >= 130 ? 1 : 0;
	bRide = Scenario == 129 || Scenario == 132;
	const FTransform Pier = Boat->LandingFrame(From);
	if (bRide)
	{
		Note = From ? TEXT("East Market to Crown Quay") : TEXT("Crown Quay to East Market");
		Way.Add(Position(Pier,0.,7.31));
		Way.Add(Position(Pier,0.,5.48));
		Way.Add(Position(Pier,0.,3.227));
		Way.Add(Position(Pier,0.,.0));
		const FTransform Far = Boat->LandingFrame(1-From);
		Way.Add(Position(Far,.0,0.));
		Way.Add(Position(Far,.0,From ? 7.41 : 10.42));
		FinalLook = From ? Aim(Far,0.,1.,.145) : Aim(Far,0.,1.,.214);
	}
	else if (Id == 128)
	{
		Note = TEXT("Crown boarding bridge");
		Way.Add(Position(Pier,.0,17.446,.01));
		Way.Add(Position(Pier,.0,6.672));
		FinalLook = Aim(Pier,0.,-1.,.046);
	}
	else if (Id == 130)
	{
		Note = TEXT("Three flights to the compass court");
		Way.Add(Position(Pier,.0,9.45));
		Way.Add(Position(Pier,.0,51.81,6.049));
		FinalLook = Aim(Pier,-.706,1.,.09);
	}
	else if (Id == 131)
	{
		Note = TEXT("From the lantern to East Market");
		Way.Add(Position(Pier,.0,58.6,6.049));
		Way.Add(Position(Pier,-49.83,58.6,4.839));
		Way.Add(Position(Pier,-53.6,54.03,4.839));
		FinalLook = Aim(Pier,-1.,-.06,-.075);
	}
	else { return false; }
	Start = StartFoot = Way[0];
	Facing = (Way[1]-Start).GetSafeNormal();
	return true;
}

void FSpaceFerryTake::Walk(ASpaceCharacter& Walker, const FString& Shots, double Dt)
{
	using namespace FerryTake;
	ASpaceCharacter::FCommands Input;
	Elapsed += Dt;
	const ASpaceSite* Town = Site.Get();
	const auto* Boat = Town ? Town->ScenicFerry() : nullptr;
	if (!Boat || Elapsed <= .61) { Walker.Script = Input; return; }
	const FVector Up = Town->GetActorUpVector();
	const FVector Foot = Feet(Walker);
	const FVector Eye = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(Eye,Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up,Ahead);
	const FTransform Cabin = Boat->CabinFrame();
	const FTransform Pier = Boat->LandingFrame(From);
	const double Height = FVector::DotProduct(Up,Foot-StartFoot)*.01;
	MaxFoot = FMath::Max(MaxFoot,Height);
	MinFoot = FMath::Min(MinFoot,Height);
	MinHorizon = FMath::Min(MinHorizon,FVector::DotProduct(Walker.GetActorUpVector(),Up));
	bool bWalk = Way.IsValidIndex(Leg);
	bool bAdjust = true;
	FVector Target = FinalLook;
	if (bRide && bWalk)
	{
		const auto* File = From ? TEXT("tide_132_gate.png") : TEXT("tide_129_gate.png");
		if (Leg == 2 && !Boat->OpenAt(From))
		{
			Target = Aim(Pier,0.,-1.,.26);
			bWalk = false;
		}
		else if (Leg == 3 && !From && Hold < 7.21)
		{
			// Stay half inside for longer than a normal departure countdown.
			Hold += Dt;
			Target = Aim(Pier,-1.,-.29,.015);
			bUnsafe |= !Boat->OpenAt(From);
			bWalk = false;
			if (Hold > 2.) { Still(Shots,File,bGateShot); }
		}
		else if (Leg == 4)
		{
			bWalk = false;
			Target = Aim(Cabin,0.,-1.,.265);
			if (!Boat->UnderWay() && Riding <= .0)
			{
				if (!bPrompt && Boat->OpenAt(From) && Walker.FocusPrompt().Contains(From ? TEXT("Crown Quay") : TEXT("East Market")))
				{
					bPrompt = true;
					Input.bUse = true;
				}
				if (bPrompt || !From) { Target = Aim(Cabin,.284,From ? -1. : 1.,-.035); }
			}
			if (Boat->UnderWay())
			{
				Riding += Dt;
				const double Time = Boat->SailingClock();
				const FVector Local = Cabin.InverseTransformPositionNoScale(Foot);
				const FVector CabinAhead = Cabin.InverseTransformVectorNoScale(Ahead).GetSafeNormal2D();
				const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(
					FVector::DotProduct(Cabin.GetUnitAxis(EAxis::X),Pier.GetUnitAxis(EAxis::Y)),
					FVector::DotProduct(Cabin.GetUnitAxis(EAxis::X),Pier.GetUnitAxis(EAxis::X))));
				Course += FMath::UnwindDegrees(Yaw-PrevYaw);
				PrevYaw = Yaw;
				WorstSlip = FMath::Max(WorstSlip,Local.Size2D());
				JumpHeight = FMath::Max(JumpHeight,Local.Z);
				bUnsafe |= Boat->DoorOpening() > .001 || Local.Z < -13. || Local.Z > 119.;
				if (!From && Time > 8. && !bJump)
				{
					Input.bJump = true;
					bJump = true;
				}
				// Let go of both axes while the launch turns. The measured
				// direction is the actual player gaze relative to the deck.
				Target = Aim(Cabin,.284,From ? -1. : 1.,-.035);
				if (Time > 3.)
				{
					bAdjust = false;
					if (LastLook.IsNearlyZero()) { LastLook = CabinAhead; }
					const double Dot = FMath::Clamp(FVector::DotProduct(LastLook,CabinAhead),-1.,1.);
					HeadSwing = FMath::Max(HeadSwing,FMath::RadiansToDegrees(FMath::Acos(Dot)));
				}
				if (Time > 13.) { Still(Shots,From ? TEXT("tide_132_headland.png") : TEXT("tide_129_channel.png"),bViewShot); }
				if (Time > (From ? 39. : 27.)) { Still(Shots,From ? TEXT("tide_132_skyline.png") : TEXT("tide_129_tower.png"),bTurnShot); }
			}
			else if (Riding > .0)
			{
				Target = Aim(Cabin,0.,1.,.016);
				if (Boat->OpenAt(1-From) && FVector::DotProduct(Ahead,Target) > .986) { ++Leg; }
			}
		}
		if (Leg == 5 && !Boat->OpenAt(1-From)) { bUnsafe = true; }
	}
	if (bWalk)
	{
		const FVector Delta = FVector::VectorPlaneProject(Way[Leg]-Foot,Up);
		if (Delta.Size() < 11.) { ++Leg; Target = Ahead; }
		else
		{
			Target = Delta.GetSafeNormal();
			const double Speed = FMath::Clamp(Delta.Size()/61.,.21,1.);
			Input.bWalk = bRide || Id == 128 || Delta.Size()<180.;
			Input.Forward = Speed*FVector::DotProduct(Target,Ahead);
			Input.Right = Speed*FVector::DotProduct(Target,Right);
			bMoved = true;
			if (Id == 130 && Height > 5.9) { Still(Shots,TEXT("tide_130_gallery.png"),bViewShot); }
		}
	}
	if (bAdjust)
	{
		const double Limit = Dt*2.43;
		const double Yaw = FMath::Atan2(FVector::DotProduct(Target,Right),FVector::DotProduct(Target,Ahead));
		const auto Pitch = [&](const FVector& Dir) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(Dir,Up),-1.,1.)); };
		Input.YawRad = FMath::Clamp(Yaw,-Limit,Limit);
		Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(Eye),-Limit,Limit);
	}
	if (Leg==Way.Num() && FVector::DotProduct(Eye,FinalLook)>.99) { Settled += Dt; }
	Walker.Script = Input;
}

bool FSpaceFerryTake::Finish(ASpaceCharacter& Walker,FString& Note) const
{
	Walker.Script = ASpaceCharacter::FCommands();
	const ASpaceSite* Town = Site.Get();
	if (!Town || !Town->ScenicFerry() || Way.IsEmpty()) { return false; }
	const FVector Here = FerryTake::Feet(Walker);
	const FVector Up = Town->GetActorUpVector();
	const FVector Delta = Here-Way.Last();
	const double Error = FVector::VectorPlaneProject(Delta,Up).Size();
	const double Height = FVector::DotProduct(Delta,Up);
	Note += FString::Printf(TEXT(", route %d/%d, error %.0f cm, height %+.0f cm, levels %+.2f..%+.2f m"),
		Leg-1,Way.Num()-1,Error,Height,MinFoot,MaxFoot);
	if (bRide)
	{
		const auto* Boat = Town->ScenicFerry();
		const bool bLanded = Boat->OpenAt(1-From) && Error < 37. && FMath::Abs(Height) < 23.;
		Note += FString::Printf(TEXT(", trip=%d-%d landed=%d hold=%.1fs request=%d ride=%.1fs turn=%.1f deg view=%.2f deg slip=%.1f cm jump=%.0f cm unsafe=%d"),
			From,1-From,bLanded,Hold,bPrompt,Riding,Course,HeadSwing,WorstSlip,JumpHeight,bUnsafe);
		if (!bLanded || bUnsafe || WorstSlip > 44. || HeadSwing > 5. || !bViewShot || !bTurnShot
			|| Riding < Boat->SailingTime(From)-.76 || FMath::Abs(Course-(From ? 360. : 0.)) > 2.1
			|| (From ? !bPrompt : !bGateShot || Hold < 7.1 || !bJump || JumpHeight < 27.)) { return false; }
	}
	if ((Id == 128 && MaxFoot < 1.19) || (Id == 130 && MaxFoot < 5.95) || (Id == 131 && MinFoot < -1.51)) { return false; }
	return bMoved && Finished() && Leg == Way.Num() && MinHorizon > .998 && MinFoot > -1.56
		&& Error < 37. && FMath::Abs(Height) < 23. && !Walker.GetCharacterMovement()->IsFalling();
}
