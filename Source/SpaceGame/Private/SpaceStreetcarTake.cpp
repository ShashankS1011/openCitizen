#include "SpaceStreetcarTake.h"

#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "SpaceStreetcar.h"
#include "UnrealClient.h"

namespace QuayTake
{
	static FVector Position(const FTransform& Frame, double X, double Y, double Z=34.6)
	{
		return Frame.TransformPositionNoScale(FVector(X,Y,Z));
	}

	static FVector Feet(const ASpaceCharacter& Walker)
	{
		return Walker.GetActorLocation()-Walker.GetActorUpVector()*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

bool FSpaceStreetcarTake::Begin(int32 Scenario, ASpaceSite& Town, FVector& Start, FVector& Facing, FString& Note)
{
	using namespace QuayTake;
	using namespace SpaceStreetMotion;
	*this = FSpaceStreetcarTake();
	Id = Scenario;
	Site = &Town;
	const auto* Line = Town.Streetcars();
	if (!Line) { Note=TEXT("Missing Q1. Requires -MeridianNext -MeridianStreetcars"); return false; }
	double Best=1.e6;
	if (Id==183)
	{
		// Cars may have made many journeys before this scenario starts.
		// Find a free crossing on the long straight away from any stops.
		const auto Axis=Line->Stop(0);
		for (int32 I=0; I<FleetSize; ++I)
		{
			for (double D=15.6; D<144. && D<Best; D+=2.)
			{
				const FTransform Frame=Line->Ahead(I,D);
				const FVector P=Frame.GetLocation();
				const auto Local=Axis.InverseTransformPositionNoScale(P);
				if (Local.X< -1540. || Local.X>5220.) { continue; }
				bool bFree=true;
				for (int32 J=0; J<StopCount; ++J)
				{
					bFree &= FVector::DistSquared(Line->Stop(J).GetLocation(),P)>FMath::Square(1350.);
				}
				for (int32 J=0; J<FleetSize; ++J)
				{
					bFree &= FVector::DistSquared(Line->Frame(J).GetLocation(),P)>FMath::Square(1100.);
				}
				if (!bFree) { continue; }
				Best=D;
				Car=I;
				Crossing=Frame;
			}
		}
		if (Car==INDEX_NONE) { Note=TEXT("No open crossing on Q1"); return false; }
		Leg=ELeg::Road;
		Note=FString::Printf(TEXT("Pedestrian ahead of Q1 car %d (%.1fm)"),Car,Best);
		Start=Position(Crossing,0.,0.,1.);
		Facing=-Crossing.GetUnitAxis(EAxis::X);
		Landing=Position(Crossing,0.,-432.,.0);
	}
	else
	{
		// A car pulling in is ideal. Do not start in front of a car which
		// is about to depart. Leave enough time for the approach on foot.
		for (int32 I=0; I<FleetSize; ++I)
		{
			const auto& C=Line->Service(I);
			const bool bNow=(C.Open() && C.Dwell>5.3) || C.Phase==EStop::Extending || C.Phase==EStop::Opening;
			const int32 Stop=bNow ? C.Station : C.Next();
			const double D=Line->DistanceTo(I,Stop)+(bNow ? 0. : 1.);
			if (D<Best) { Car=I; From=Stop; Best=D; }
		}
		To=Id==184 ? (From+1)%StopCount : From;
		Leg=ELeg::Platform;
		Note=FString::Printf(TEXT("Q1 car %d from %d to %d"),Car,From,To);
		const FTransform Stop=Line->Stop(From);
		Start=Position(Stop,0.,321.,18.4);
		Facing=-Stop.GetUnitAxis(EAxis::Y);
		Landing=Position(Line->Stop(To),0.,325.,18.4);
	}
	return true;
}

void FSpaceStreetcarTake::Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	using namespace QuayTake;
	ASpaceCharacter::FCommands Input;
	const auto* Town=Site.Get();
	const auto* Line=Town ? Town->Streetcars() : nullptr;
	Clock+=Dt;
	if (!Line || Clock<.5 || Walker.IsDown() || Finished()) { Walker.Script=Input; return; }
	const auto& C=Line->Service(Car);
	const FTransform Cabin=Line->Frame(Car);
	const FVector Up=Town->GetActorUpVector();
	const FVector Foot=Feet(Walker);
	const FVector Eye=Walker.LookDirection().GetSafeNormal();
	const FVector Ahead=FVector::VectorPlaneProject(Eye,Up).GetSafeNormal();
	const FVector Right=FVector::CrossProduct(Up,Ahead);
	const FVector At=Cabin.InverseTransformPositionNoScale(Foot);
	const FVector Bow=Cabin.GetUnitAxis(EAxis::X);
	const FVector Head=Walker.InteractionHeadCm();
	const auto Windshield=Position(Cabin,309.,0.,174.);
	const bool bClaimed=Walker.IsInSmartObjectSlot() && Walker.ActiveSmartObjectClaim().MovingSeatIndex!=INDEX_NONE;
	if (Id==185 && bClaimed) { bKitInSeat |= Walker.HasVisibleBackKit(); }
	const auto Photo=[&](int32 Bit, const TCHAR* Name)
	{
		if (Photos&Bit || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Directory,true);
		FScreenshotRequest::RequestScreenshot(Directory / Name,false,false);
		Photos|=Bit;
	};

	// Movement and camera vectors are independent, as on a keyboard and
	// mouse. During turns we deliberately leave both look axes alone.
	FVector Look=Windshield-Head;
	const auto Goto=[&](FVector Goal, double Tolerance=10.)
	{
		const FVector Delta=FVector::VectorPlaneProject(Goal-Foot,Up);
		if (Delta.SizeSquared()<FMath::Square(Tolerance)) { return true; }
		const FVector Dir=Delta.GetSafeNormal();
		const double Pace=FMath::Clamp(Delta.Size()/52.,.21,1.);
		Input.Forward=Pace*Dir.Dot(Ahead);
		Input.Right=Pace*Dir.Dot(Right);
		Input.bWalk=true;
		return false;
	};
	const auto MoveOn=[&](ELeg Next) { Leg=Next; Wait=0.; };
	Wait+=Dt;
	if (const ASpaceNpc* DriverNpc=Line->Operator(Car); DriverNpc && !DriverNpc->IsHidden())
	{
		const FVector P=Cabin.InverseTransformPositionNoScale(DriverNpc->FloorPoint());
		Driver=FMath::Max(Driver,FVector::Dist(P,FVector(269.3,.0,34.6)));
		if (C.Speed>.2) { DriverTime+=Dt; }
	}
	// The car's side sill is at 125 cm. The deliberate door hold begins
	// further out on the bridging step. Test every frame until fully in,
	// including the first frame of walking inward from that threshold.
	if (Leg==ELeg::Hold || Leg==ELeg::Board)
	{
		const double Drop=FMath::Abs(At.Z-34.6);
		WorstFloor=FMath::Max(WorstFloor,Drop);
		if (Drop>23. || FMath::Abs(At.X)>53. || At.Y>201. || At.Y<0. ||
			!C.Open() || C.Moving() || C.Station!=From || C.Speed>.001) { Unsafe|=128; }
	}
	if (Id!=183 && Leg>=ELeg::Aisle && Leg<=ELeg::Door)
	{
		const double Drop=FMath::Abs(At.Z-34.6);
		WorstFloor=FMath::Max(WorstFloor,Drop);
		if (Drop>23. || FMath::Abs(At.X)>348.9 || FMath::Abs(At.Y)>125.) { Unsafe|=1; }
		if (C.Moving() && (C.Step>.001 || C.Door>.001)) { Unsafe|=2; }
		if (!LastAxis.IsNearlyZero())
		{
			Course+=FMath::RadiansToDegrees(FMath::Atan2(Up.Dot(LastAxis.Cross(Bow)),LastAxis.Dot(Bow)));
		}
		LastAxis=Bow;
		Distance=C.Total-AtStart;
		Stops=C.Calls-Calls;
		if (C.Open() && C.Station==To && Stops>0 && Leg==ELeg::Ride)
		{
			MoveOn(Id==185 ? ELeg::Stand : ELeg::Door);
		}
	}
	switch (Leg)
	{
	case ELeg::Road:
		Brake=FMath::Min(Brake,At.X);
		if (At.X<427. || FMath::Abs(At.Z)>17.) { Unsafe|=4; }
		if (C.Brake && C.Speed<.055 && At.X<566.)
		{
			Slowed+=Dt;
			if (Slowed>.31) { Photo(1,TEXT("q1_183_approach.png")); }
			if (Slowed>1.32) { MoveOn(ELeg::Clear); }
		}
		break;
	case ELeg::Clear:
		if (Goto(Landing)) { MoveOn(ELeg::Resume); }
		break;
	case ELeg::Resume:
		Look=Position(Cabin,-119.,0.,174.)-Head;
		if (At.X< -443. && C.Speed>.6)
		{
			Photo(2,TEXT("q1_183_passing.png"));
			if (At.X< -1032.) { MoveOn(ELeg::Look); }
		}
		break;
	case ELeg::Platform:
		Look=Position(Line->Stop(From),0.,0.,168.)-Head;
		if (C.Open() && C.Station==From && C.Dwell>3.75)
		{
			Photo(1,Id==184 ? TEXT("q1_184_open.png") : TEXT("q1_185_platform.png"));
			AtStart=C.Total;
			Calls=C.Calls;
			MoveOn(ELeg::Enter);
		}
		break;
	case ELeg::Enter:
		Look=Position(Cabin,0.,-155.,157.)-Head;
		if (!C.Open() || C.Station!=From) { Unsafe|=8; }
		if (Goto(Position(Cabin,0.,Id==184 ? 137.5 : 0.)))
		{
			if (Id==184) { MoveOn(ELeg::Hold); }
			else { MoveOn(ELeg::Aisle); }
		}
		break;
	case ELeg::Hold:
		Look=Position(Cabin,158.,146.,171.)-Head;
		if (!C.Open() || C.Station!=From || At.Y<84. || At.Y>201.) { Unsafe|=16; }
		if (C.Waiting) { Hold+=Dt; }
		if (Hold>7.8 && C.Waiting && C.Dwell<1.86)
		{
			Photo(2,TEXT("q1_184_hold.png"));
			if (Hold>8.42) { MoveOn(ELeg::Board); }
		}
		break;
	case ELeg::Board:
		Look=Position(Cabin,246.,0.,171.)-Head;
		Goto(Position(Cabin,0.,0.));
		if (At.Y<94.)
		{
			Crossed=At.Y;
			MoveOn(ELeg::Aisle);
		}
		break;
	case ELeg::Aisle:
		Look=Position(Cabin,246.,0.,171.)-Head;
		if (Goto(Position(Cabin,0.,0.))) { MoveOn(Id==184 ? ELeg::Depart : ELeg::Choose); }
		break;
	case ELeg::Depart:
		if (Wait>.83) { Photo(4,TEXT("q1_184_operator.png")); }
		if (C.Moving() && C.Speed>.67) { MoveOn(ELeg::Stroll); }
		break;
	case ELeg::Stroll:
		Look=Position(Cabin,-304.,0.,158.)-Head;
		if (C.Speed>.7)
		{
			Backward=FMath::Max(Backward,-At.X);
			if (Goto(Position(Cabin,-201.,0.))) { MoveOn(ELeg::Return); }
		}
		break;
	case ELeg::Return:
		Look=Position(Cabin,114.,-89.,166.)-Head;
		if (C.Speed>.7)
		{
			Forward=FMath::Max(Forward,Backward+At.X);
			if (Goto(Position(Cabin,0.,0.))) { MoveOn(ELeg::Ride); }
		}
		break;
	case ELeg::Choose:
		Look=Position(Cabin,-209.3,-89.4,118.)-Head;
		if (Goto(Position(Cabin,-182.,0.))) { MoveOn(ELeg::Sit); }
		break;
	case ELeg::Sit:
		Look=Position(Cabin,-209.3,-89.4,118.)-Head;
		if (bClaimed)
		{
			Seat=Walker.ActiveSmartObjectClaim().MovingSeatIndex;
			MoveOn(ELeg::Seat);
		}
		else if (Walker.IsFocusingOn(Town) && Walker.FocusPrompt().Contains(TEXT("seat")) && Wait>.55)
		{
			bKitAtEntry=Walker.HasVisibleBackKit();
			Photo(2,TEXT("q1_185_window.png"));
			bPrompt=Input.bUse=true;
			Wait=0.;
		}
		break;
	case ELeg::Seat:
		Look=Cabin.TransformVectorNoScale(FVector(.632,1.,.071));
		if (!bClaimed || Walker.ActiveSmartObjectClaim().MovingSeatIndex!=Seat) { Unsafe|=32; }
		if (Wait>1.13)
		{
			Photo(4,TEXT("q1_185_seat.png"));
			MoveOn(ELeg::Ride);
		}
		break;
	case ELeg::Ride:
		if (Id==185)
		{
			if (!bClaimed || Walker.ActiveSmartObjectClaim().MovingSeatIndex!=Seat) { Unsafe|=32; }
			const FVector Hip=Cabin.InverseTransformPositionNoScale(Walker.ActiveSmartObjectClaim().SeatHipWorldCm);
			SeatSlip=FMath::Max(SeatSlip,FVector::Dist(At,Hip-FVector(0.,0.,64.5)));
		}
		if (Id==184 && Wait<1.21)
		{
			Look=Cabin.TransformVectorNoScale(FVector(.372,1.,.039));
		}
		else
		{
			Look=FVector::ZeroVector;
			const FVector LocalEye=Cabin.InverseTransformVectorNoScale(Eye);
			if (LastLook.IsNearlyZero()) { LastLook=LocalEye; StableFoot=At; }
			Gaze=FMath::Max(Gaze,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(LastLook.Dot(LocalEye),-1.,1.))));
			Sway=FMath::Max(Sway,FVector::Dist(At,StableFoot));
			if (C.Speed>1.) { FreeLook+=Dt; }
			if (FreeLook>2.) { Photo(8,Id==184 ? TEXT("q1_184_window.png") : TEXT("q1_185_depart.png")); }
			if (FMath::Abs(Course)>94.) { Photo(16,TEXT("q1_185_turn.png")); }
			if (Stops==2 && C.Open()) { Photo(32,TEXT("q1_185_halfway.png")); }
		}
		break;
	case ELeg::Stand:
		Look=FVector::ZeroVector;
		if (!bClaimed)
		{
			bKitOnReturn=Walker.HasVisibleBackKit();
			bReturn=FMath::Abs(At.Y)<25. && At.X< -88. && FMath::Abs(At.Z-34.6)<16.;
			MoveOn(ELeg::Door);
		}
		else if (Wait>.38) { Input.bUse=true; Wait=.0; }
		break;
	case ELeg::Door:
		Look=Position(Cabin,.0,241.,174.)-Head;
		if (!C.Open() || C.Station!=To) { Unsafe|=64; }
		if (Goto(Position(Cabin,0.,0.))) { MoveOn(ELeg::Exit); }
		break;
	case ELeg::Exit:
		Look=Position(Line->Stop(To),.0,656.,178.)-Head;
		if (!C.Open() || C.Station!=To) { Unsafe|=64; }
		if (Goto(Landing)) { MoveOn(ELeg::Alight); }
		break;
	case ELeg::Alight:
		Look=Position(Line->Stop(To),0.,-291.,177.)-Head;
		if (Wait>.63)
		{
			WorstFloor=FMath::Max(WorstFloor,FMath::Abs((Landing-Foot).Dot(Up)));
			MoveOn(ELeg::Look);
		}
		break;
	case ELeg::Look:
		if (Id==183) { Look=Position(Crossing,1166.,147.,235.)-Head; }
		else { Look=Position(Line->Stop(To),97.,0.,194.)-Head; }
		if (Wait>1.62 && Look.GetSafeNormal().Dot(Eye)>.984) { MoveOn(ELeg::End); }
		break;
	case ELeg::End:
		break;
	}
	if (!Look.IsNearlyZero())
	{
		const double Limit=Dt*2.794;
		Look.Normalize();
		const double Yaw=FMath::Atan2(Look.Dot(Right),Look.Dot(Ahead));
		const auto Pitch=[&](const FVector& V){return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.));};
		Input.YawRad=FMath::Clamp(Yaw,-Limit,Limit);
		Input.PitchRad=FMath::Clamp(Pitch(Look)-Pitch(Eye),-Limit,Limit);
	}
	Walker.Script=Input;
}

bool FSpaceStreetcarTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	Walker.Script=ASpaceCharacter::FCommands();
	if (!Site.IsValid() || !Site->Streetcars()) { return false; }
	const double Error=FVector::Dist(QuayTake::Feet(Walker),Landing);
	const auto& C=Site->Streetcars()->Service(Car);
	bool Ok=Finished() && !Walker.IsDown() && !Walker.IsInSmartObjectSlot() && Error<31. && !Unsafe &&
		!Walker.GetCharacterMovement()->IsFalling() && (ASpaceNpc::AreNpcsDisabled() || (Driver<12. && DriverTime>.2));
	Note+=FString::Printf(TEXT(", leg=%d elapsed=%.1fs curb=%.1fcm unsafe=%d control=%.1fcm/%.1fs speed=%.1f station=%d doors=%.2f"),
		static_cast<int32>(Leg),Clock,Error,Unsafe,Driver,DriverTime,C.Speed,C.Station,C.Door);
	Note+=FString::Printf(TEXT(" phase=%d at=%.2fm waiting=%d braking=%d"),static_cast<int32>(C.Phase),C.S,C.Waiting,C.Brake);
	if (Id==183)
	{
		Ok &= Brake>=427. && Brake<566. && Slowed>1.28 && (Photos&3)==3;
		Note+=FString::Printf(TEXT(", stop=%.1fcm stationary=%.2fs brake=%d"),Brake,Slowed,Ok);
	}
	else
	{
		Ok &= WorstFloor<22. && FreeLook>1. && Gaze<5. && Sway<32. && (Photos&15)==15;
		Note+=FString::Printf(TEXT(", calls=%d rail=%.2fm floor=%.1fcm gaze=%.1f slip=%.1fcm free=%.1fs turn=%.1f"),
			Stops,Distance,WorstFloor,Gaze,Sway,FreeLook,Course);
		if (Id==184)
		{
			Ok &= Stops==1 && Hold>8.3 && Crossed>0. && Crossed<94. && Forward>164. && Backward>164. && Distance>44.;
			Note+=FString::Printf(TEXT(", door=%.1fs entered=%.1fcm aisle=%.2f+%.2fm passage=%d"),Hold,Crossed,Backward*.01,Forward*.01,Ok);
		}
		else
		{
			Ok &= Stops==4 && FMath::Abs(FMath::Abs(Course)-360.)<3. && Distance>355. && Distance<362. &&
				bReturn && bPrompt && Seat!=INDEX_NONE && SeatSlip<11. && (Photos&63)==63 &&
				bKitAtEntry && !bKitInSeat && bKitOnReturn;
			Note+=FString::Printf(TEXT(", pack=%d/%d/%d"),bKitAtEntry,bKitInSeat,bKitOnReturn);
			Note+=FString::Printf(TEXT(", seat=%d offset=%.1fcm aisle=%d prompt=%d circuit=%d"), Seat,SeatSlip,bReturn,bPrompt,Ok);
		}
	}
	return Ok;
}
