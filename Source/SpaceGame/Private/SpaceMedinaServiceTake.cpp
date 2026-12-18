#include "SpaceMedinaServiceTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBastionWalk.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace MedinaServiceTake
{
	static FVector Feet(const ASpaceCharacter& Walker, const FVector& Up)
	{
		return Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	static void Shot(const FString& Dir, const TCHAR* Name, bool& bTaken)
	{
		if (bTaken || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Dir, true);
		FScreenshotRequest::RequestScreenshot(Dir / Name,false,false);
		bTaken = true;
	}
}

bool FSpaceMedinaServiceTake::Begin(int32 Scenario, ASpaceSite& Site, FVector& Start, FVector& Facing, FString& Note)
{
	*this = FSpaceMedinaServiceTake();
	Id = Scenario;
	Town = &Site;
	const FString Key = Id >= 230 ? TEXT("bldg_00047_u0") : Id == 136 ? TEXT("bldg_00140") : Id >= 137 ? TEXT("bldg_00072")
		: Id == 134 ? TEXT("medina_house_24172") : TEXT("bldg_00272");
	const auto* Room = Site.CityInteriors().FindBuildingById(Key);
	if (!Room) { Note = TEXT("Missing Medina unit ") + Key; return false; }
	auto World = [&](double X, double Y, double Z)
	{
		return Site.ToWorld(Room->BuildingLocalToSiteM(FVector(X,Y,Z)));
	};
	FinalUp = Site.GetActorUpVector();
	if (Id==230 || Id==231)
	{
		using namespace SpaceBastionWalk;
		From=Id==230 ? 0 : 3;
		LastStop=From;
		To=3-From;
		Note=From ? TEXT("West bastion, upper alcove to the spice hall")
			: TEXT("West bastion, spice hall to the upper alcove");
		Lift=Site.Elevators().IndexOfByPredicate([&](const auto& E) { return E.ShaftId==Key+TEXT("_elev_0"); });
		if (!Site.Elevators().IsValidIndex(Lift) || Site.Elevators()[Lift].Stops.Num()!=4
			|| !Site.Elevators()[Lift].bFittedSalvageCar || Room->ShellPartId!=TEXT("kwg_wall_corner_bastion_16m"))
		{
			Note+=TEXT(" / missing bastion or hoist"); return false;
		}
		auto Lane=[&](const auto& Marks,int32 Floor,bool bBack)
		{
			for (int32 I=0; I<static_cast<int32>(UE_ARRAY_COUNT(Marks)); ++I)
			{
				const auto P=Marks[bBack ? UE_ARRAY_COUNT(Marks)-1-I : I];
				Path.Add(World(P.X,P.Y,Floor*3.6));
			}
		};
		if (From) { Lane(Loft,From,false); } else { Lane(Hall,From,false); }
		CabFacing=(World(Car.X,0.,.0)-World(Car.X,Car.Y,.0)).GetSafeNormal();
		Waiting=World(Car.X,.864,From*3.6+1.491);
		Path.Add(World(Car.X,Car.Y,From*3.6));
		InCar=Path.Num();
		Path.Add(World(Car.X,Car.Y,To*3.6));
		if (From) { Lane(Hall,To,true); } else { Lane(Loft,To,true); }
		EndLook=From ? World(-3.104,-1.616,1.191) : World(-6.017,-3.13,11.931);
	}
	else if (Id >= 136)
	{
		const TCHAR* Expected = Id == 136 ? TEXT("ww01_weavers") : TEXT("ww01_spice");
		if (Room->ShellPartId != Expected || Room->FloorCount != 3)
		{
			Note = TEXT("Wall Walk requires the six wall houses and PublicPlaces lift");
			return false;
		}
		if (Id == 136)
		{
			Note = TEXT("Indigo Loom / street to vendor");
			Path.Add(World(.0,12.615,-.433));
			Path.Add(World(.0,5.341,.0));
			Path.Add(World(-2.331,4.254,.0));
			Counter = World(-3.754,4.461,1.02);
			EndLook = World(-4.254,4.461,1.419);
			CabFacing = (Path[0]-Path[1]).GetSafeNormal();
		}
		else
		{
			Lift = Site.Elevators().IndexOfByPredicate([Key](const auto& Car)
			{
				return Car.ShaftId == Key + TEXT("_elev_0");
			});
			FloorCount = 3;
			if (!Site.Elevators().IsValidIndex(Lift) || Site.Elevators()[Lift].Stops.Num()!=FloorCount
				|| !Site.Elevators()[Lift].bFittedSalvageCar)
			{
				Note = TEXT("Missing three-stop perimeter hoist");
				return false;
			}
			constexpr double X = 3.932, Y = 3.093;
			constexpr double Height[] = {0., 3.98, 7.59};
			From = Id - 137;
			To = (From+1)%FloorCount;
			LastStop = From;
			const double Z = Height[From], H = Height[To];
			ExpectedTravelCm = FMath::Abs(H-Z)*100.;
			CabFacing = (World(X,5.689,.0)-World(X,Y,.0)).GetSafeNormal();
			Waiting = World(X,5.689,Z+1.431);
			if (From == 0)
			{
				Note = TEXT("Karran Spice / street to upstairs flat");
				Path.Add(World(.0,12.615,-.242));
				Path.Add(World(.0,5.626,Z));
			}
			else if (From == 1)
			{
				Note = TEXT("Karran Spice / through bedroom slider to rooftop tea");
				Path.Add(World(-3.692,5.477,Z));
				Path.Add(World(-.412,5.61,Z));
				Path.Add(World(1.708,5.798,Z));
			}
			else
			{
				Note = TEXT("Karran Spice / rooftop back to the market");
				Path.Add(World(1.163,6.243,Z));
			}
			Path.Add(World(X,5.689,Z));
			Path.Add(World(X,Y,Z));
			InCar = Path.Num();
			Path.Add(World(X,Y,H));
			Path.Add(World(X,5.689,H));
			if (To == 1)
			{
				Path.Add(World(1.657,5.805,H));
				Path.Add(World(-.802,5.611,H));
				Path.Add(World(-3.692,5.477,H));
				EndLook = World(-4.538,2.815,H+.903);
			}
			else if (To == 2)
			{
				Path.Add(World(1.163,6.243,H));
				// Sight along the two cushions to the teapot.
				EndLook = World(-.114,4.829,H+.683);
			}
			else
			{
				Path.Add(World(.0,5.626,H));
				Path.Add(World(.0,12.615,-.242));
				EndLook = World(.0,8.411,3.799);
			}
		}
	}
	else if (Id == 134)
	{
		Note = TEXT("Caravan Rooms / check in");
		const FSpaceCityInteriorProp* Desk = Room->Props.FindByPredicate([](const auto& Prop)
		{
			return Prop.PropId == TEXT("medina_house_24172_p0") && Prop.PartId == TEXT("arch_checkout_pos_counter");
		});
		if (!Desk) { Note += TEXT(" / wrong desk"); return false; }
		const FVector P = Desk->LocalPosM;
		// The counter is rotated 90 deg in this room. The customer arrives
		// at the left service point facing the two illuminated buttons.
		Path.Add(World(P.X+1.823,P.Y-1.259,P.Z));
		Path.Add(World(P.X+.891,P.Y-.581,P.Z));
		Counter = World(P.X-.338,P.Y,P.Z+1.02);
		EndLook = Counter + FinalUp*19.;
	}
	else
	{
		if (Room->ShellPartId != TEXT("pp01_wellhouse"))
		{
			Note = TEXT("Wellhouse 07 needs the PublicPlaces kit");
			return false;
		}
		Lift = Site.Elevators().IndexOfByPredicate([](const auto& Car)
		{
			return Car.ShaftId == TEXT("bldg_00272_elev_0");
		});
		if (!Site.Elevators().IsValidIndex(Lift) || Site.Elevators()[Lift].Stops.Num()!=4
			|| !Site.Elevators()[Lift].bFittedSalvageCar)
		{
			Note = TEXT("Missing four-stop Kharis hoist");
			return false;
		}
		From = Id == 133 ? 0 : 3;
		LastStop = From;
		To = 3-From;
		const double Floor = From*3.6, Destination = To*3.6;
		constexpr double C = 2.423;
		CabFacing = (World(C,-1.,.0)-World(C,C,.0)).GetSafeNormal();
		Waiting = World(C,-.721,Floor+1.431);
		if (!From)
		{
			Note = TEXT("Wellhouse 07 / supply stairs to upper cistern");
			Path.Add(World(.0,-7.5,-.348));
			Path.Add(World(.0,-3.386,0.));
			Path.Add(World(.013,-2.292,0.));
		}
		else
		{
			Note = TEXT("Wellhouse 07 / back to the square");
			Path.Add(World(.823,-1.115,Floor));
		}
		Path.Add(World(2.409,-.721,Floor));
		Path.Add(World(C,C,Floor));
		InCar = Path.Num();
		Path.Add(World(C,C,Destination));
		Path.Add(World(C,-.721,Destination));
		if (!From)
		{
			Path.Add(World(.277,-1.264,Destination));
			EndLook = World(-3.374,-2.47,Destination+1.352);
		}
		else
		{
			Path.Add(World(.013,-2.292,.0));
			Path.Add(World(0.,-3.386,.0));
			Path.Add(World(0.,-7.5,-.348));
			EndLook = World(0.,-4.72,3.37);
		}
	}
	Start = StartPoint = Path[0];
	Facing = (Id == 134 ? EndLook-Start : Path[1]-Start).GetSafeNormal();
	Site.UpdateCityInteriorStreaming(Start);
	return true;
}

void FSpaceMedinaServiceTake::Step(ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	using namespace MedinaServiceTake;
	Time += Dt;
	ASpaceCharacter::FCommands Input;
	const ASpaceSite* Site = Town.Get();
	if (!Site || Path.IsEmpty()) { Walker.Script = Input; return; }
	const FVector Eye = Walker.InteractionHeadCm(), View = Walker.LookDirection().GetSafeNormal();
	const FVector Foot = Feet(Walker, FinalUp);
	const FVector Ahead = FVector::VectorPlaneProject(View, FinalUp).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(FinalUp, Ahead);
	FVector Target = (EndLook-Eye).GetSafeNormal();
	const double Entrance = Id>=230 ? 2.292 : .95;
	bool bWalk = Path.IsValidIndex(Leg) && Time > Entrance;
	const FString Prompt = Walker.FocusPrompt();
	const double Rise = FVector::DotProduct(Foot-StartPoint, FinalUp) * (From > To ? -1. : 1.);
	Peak = FMath::Max(Peak,Rise);
	WorstDropCm = FMath::Max(WorstDropCm,Peak-Rise);
	if (Id == 134 || Id == 136)
	{
		if (Id == 136 && Leg == 1 && Time < .96)
		{
			Target = (-CabFacing+FinalUp*.329).GetSafeNormal();
			if (Time>.71) { Shot(Directory,TEXT("wall_136_loom.png"),bGateShot); }
		}
		if (Leg == Path.Num())
		{
			bContact |= Prompt.Contains(TEXT("Kiosk")) || Prompt.Contains(TEXT("Talk")) || Prompt.Contains(TEXT("Trade"));
		}
	}
	else
	{
		if (!Site->Elevators().IsValidIndex(Lift)) { Walker.Script = Input; return; }
		const auto& Car = Site->Elevators()[Lift];
		const int32 Stop = Car.CurrentStopIdx;
		const bool bReady = !Car.bMoving && Car.CabDoorOpenAlpha>.99f && Car.Stops[Stop].OuterDoorOpenAlpha>.99f;
		if (Leg == 1 && Time < Entrance+.01)
		{
			Target = (-CabFacing+FinalUp*.3).GetSafeNormal();
			if (From) { Target = (Waiting-Eye).GetSafeNormal(); }
			if (Id==230) { Target=(EndLook-Eye-FinalUp*1080.).GetSafeNormal(); }
			if (Time>Entrance-.24)
			{
				const FString File = Id >= 137 ? FString::Printf(TEXT("wall_%d_start.png"),Id)
					: From ? TEXT("lift_135_cistern.png") : TEXT("lift_133_gate.png");
				Shot(Directory,*File,bGateShot);
			}
		}
		if (Leg == InCar-1 && (Stop!=From || !bReady))
		{
			bWalk = false;
			Target = -CabFacing;
			if (!bCalled && !Car.bMoving && Prompt.Contains(TEXT("CALL ELEVATOR")))
			{
				bCalled = true;
				Input.bUse = true;
			}
		}
		if (Leg == InCar)
		{
			bWalk = false;
			Target = (CabFacing-FinalUp*.076).GetSafeNormal();
			const FVector Local = Site->GetActorTransform().InverseTransformPositionNoScale(Foot);
			const double Gap = Local.Z-Car.CurrentZLocalCm;
			WorstDeltaCm = FMath::Max(WorstDeltaCm,FMath::Abs(Gap));
			if (!Site->IsInsideElevator(Walker.GetActorLocation()) || FMath::Abs(Gap)>25.) { bStall = true; }
			if (Car.bMoving)
			{
				if (Car.Phase == ASpaceSite::EElevatorPhase::Moving)
				{
					bUnsealed |= Car.CabDoorOpenAlpha > .001f || !Car.bCabDoorsBlocking;
					for (const auto& S : Car.Stops)
					{
						bUnsealed |= S.OuterDoorOpenAlpha>.001f || !S.bOuterDoorsBlocking;
					}
					if (Car.TravelElapsedSec>.43)
					{
						const FString File = Id >= 137 ? FString::Printf(TEXT("wall_%d_inside.png"),Id)
							: From ? TEXT("lift_135_inside.png") : TEXT("lift_133_inside.png");
						Shot(Directory,*File,bCarShot);
					}
				}
				bWasMoving = true;
				Dwell = 0.;
			}
			else if (bReady)
			{
				if (bWasMoving)
				{
					DistanceCm += FMath::Abs(Car.Stops[Stop].ZLocalM-Car.Stops[LastStop].ZLocalM)*100.;
					if (Stop != (LastStop+1)%FloorCount) { bStall = true; }
					LastStop = Stop;
					++Stops;
					bWasMoving = false;
				}
				Dwell += Dt;
				if (Dwell>.48 && Stop==To && Stops>0)
				{
					const FString File = Id >= 137 ? FString::Printf(TEXT("wall_%d_landing.png"),Id)
						: From ? TEXT("lift_135_desk.png") : TEXT("lift_133_roof.png");
					Shot(Directory,*File,bLandingShot);
					if (Dwell>.86) { bExit = true; ++Leg; }
				}
				else if (Dwell>.66 && Departures==Stops && FVector::DotProduct(View,Target)>.983
					&& Prompt.StartsWith(TEXT("ELEVATOR ->")))
				{
					Input.bUse = true;
					++Departures;
				}
			}
			Cycles |= 1 << (int32)Car.Phase;
		}
	}
	if (bWalk)
	{
		const FVector Delta = FVector::VectorPlaneProject(Path[Leg]-Foot,FinalUp);
		if (Delta.Size()<10.) { ++Leg; Target = View; }
		else
		{
			const FVector Heading = Delta.GetSafeNormal();
			Input.bWalk = true;
			const double Speed = FMath::Clamp(Delta.Size()/55.,.205,1.);
			Input.Forward = FVector::DotProduct(Heading,Ahead)*Speed;
			Input.Right = FVector::DotProduct(Heading,Right)*Speed;
			if (Id != 134) { Target = Heading; }
		}
	}
	const double Limit = Dt*2.486;
	const double Yaw = FMath::Atan2(FVector::DotProduct(Target,Right),FVector::DotProduct(Target,Ahead));
	const auto Pitch = [this](const FVector& Goal) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(Goal,FinalUp),-1.,1.)); };
	Input.YawRad = FMath::Clamp(Yaw,-Limit,Limit);
	Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(View),-Limit,Limit);
	if (Leg==Path.Num() && FVector::DotProduct(View,Target)>.986) { Settled += Dt; }
	Walker.Script = Input;
}

bool FSpaceMedinaServiceTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	Walker.Script = ASpaceCharacter::FCommands();
	const ASpaceSite* Site = Town.Get();
	if (!Site || Path.IsEmpty()) { return false; }
	const FVector Delta = MedinaServiceTake::Feet(Walker,FinalUp)-Path.Last();
	const double Error = FVector::VectorPlaneProject(Delta,FinalUp).Size();
	const double Height = FVector::DotProduct(Delta,FinalUp);
	const bool bReached = Leg==Path.Num() && Error < 37. && FMath::Abs(Height) < 21. && !Walker.GetCharacterMovement()->IsFalling();
	Note += FString::Printf(TEXT(", walk=%d/%d error=%.0f cm height=%+.0f cm settled=%.1f prompt=%s"),
		Leg-1, Path.Num()-1, Error, Height, Settled, *Walker.FocusPrompt());
	if (Id == 136)
	{
		Note += FString::Printf(TEXT(", loom=%d drop=%.1f cm"),bContact,WorstDropCm);
		return bReached && bContact && Done() && WorstDropCm < 32.;
	}
	if (Id == 134)
	{
		const double Range = FVector::Dist(Counter,Walker.InteractionHeadCm());
		Note += FString::Printf(TEXT(", reception=%d keys=%.0f cm"),bContact,Range);
		return bReached && bContact && Range<197. && Settled>5.;
	}
	const bool bDone = bReached && bExit && Done() && LastStop==To && Departures==Stops && Stops==(To+FloorCount-From)%FloorCount;
	Note += FString::Printf(TEXT(", lift=%d-%d landed=%d calls=%d runs=%d/%d phases=%d slip=%.1f cm drop=%.1f cm travel=%.2f m unsealed=%d"),
		From,To,bDone,bCalled,Stops,Departures,Cycles,WorstDeltaCm,WorstDropCm,.01*DistanceCm,bUnsealed);
	if (Id==230 || Id==231)
	{
		int32 Count=0, Visible=0;
		const int32 Occupied=Site->OccupiedInteriorBuildingIdx;
		const auto& Units=Site->CityInteriors().Buildings;
		const bool bInside=Units.IsValidIndex(Occupied) && Units[Occupied].BuildingId==TEXT("bldg_00047_u0");
		const bool bAll=FParse::Param(FCommandLine::Get(),TEXT("AllBastionLights"));
		for (const auto& Lamp:Site->BastionLamps)
		{
			if (Lamp.BuildingIndex!=Occupied || !Lamp.Light.IsValid()) { continue; }
			++Count;
			Visible+=int32(Lamp.Light->IsVisible());
		}
		const bool Lit=bInside && Count>=12 && Visible>0 && (bAll ? Visible==Count : Visible<Count);
		Note+=FString::Printf(TEXT(", bastion=%d inside=%d active_lights=%d/%d all=%d"),
			Lit && bDone,bInside,Visible,Count,bAll);
		if (!Lit) { return false; }
	}
	if (Id == 137 || Id == 138)
	{
		const FString Context = Walker.FocusPrompt();
		const bool bStale = Context.Contains(TEXT("ELEVATOR ->")) || Context.Contains(TEXT("CLOSE DOOR"))
			|| Context.Contains(TEXT("OPEN DOOR"));
		Note += FString::Printf(TEXT(", off_target=%d"), bStale);
		if (bStale) { return false; }
	}
	return bDone && bCarShot && bLandingShot && !bStall && !bUnsealed && Cycles==63
		&& WorstDropCm < 38. && WorstDeltaCm < 25. && FMath::Abs(DistanceCm-ExpectedTravelCm)<1.;
}
