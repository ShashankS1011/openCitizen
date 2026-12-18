#include "SpaceResidentTake.h"
#include "SpaceReviewCamera.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"
#include "SpaceResidentStride.h"
#include "SpaceSaffronStairs.h"
#include "SpaceSite.h"
#include "SpaceStreetStories.h"
#include "UnrealClient.h"

namespace
{
	constexpr double LowerWalk=SpaceSaffron::BottomY, UpperWalk=SpaceSaffron::UpperY;

	// Scout a short ascent in the actual biome. Prefer continuous ground
	// with a visible slope. Never adjust the course once walking starts.
	bool ChooseIncline(APlanetActor& Planet,FVector& Origin,FVector& Axis,double Run,double& Grade)
	{
		const FVector Up=Planet.UpAt(Origin);
		const FVector Along=FVector::VectorPlaneProject(Axis,Up).GetSafeNormal();
		const FVector Across=Up.Cross(Along);
		const FVector Mid=Origin;
		double Best=1.e4;
		for (int32 Lane=0; Lane<12; ++Lane)
		{
			const FVector Point=Mid+Along*(Lane%4-1.5)*4160.+Across*(Lane/4-1.)*3840.;
			for (int32 Index=0; Index<8; ++Index)
			{
				const FVector Course=FQuat(Up,Index*UE_PI*.25).RotateVector(Along);
				const FVector Start=Planet.GroundUnder(Point-Course*(.5*Run));
				const FVector End=Planet.GroundUnder(Point+Course*(.5*Run));
				const double Rise=(End-Start).Dot(Up);
				if (Rise<Run*.018 || Rise>Run*.28) { continue; }
				double Error=0.;
				for (double At : {.23,.51,.78})
				{
					const FVector Expected=FMath::Lerp(Start,End,At);
					Error=FMath::Max(Error,FMath::Abs((Planet.GroundUnder(Expected)-Expected).Dot(Up)));
				}
				const double Score=FMath::Abs(Rise-.135*Run)+Error*2.+FVector::Dist(Point,Mid)*.007;
				if (Error<26. && Score<Best)
				{
					Best=Score;
					Origin=Start;
					Axis=Course;
					Grade=Rise/Run;
				}
			}
		}
		return Best<1.e4;
	}
}

bool FSpaceResidentTake::Begin(int32 Id, ASpaceSite* Site, APlanetActor& Planet, FVector& Observer, FVector& Heading)
{
	End();
	*this={};
	Stage=Id;
	Count=Stage==312 || Stage==321 ? 2 : 1;
	Stills=FParse::Param(FCommandLine::Get(),TEXT("ResidentStills")) ||
		FParse::Param(FCommandLine::Get(),TEXT("AsyncReviewShots"));
	FVector Start=Observer, Forward=Heading;
	if (!Site && Stage!=310) { return false; }
	if (Stage==310)
	{
		Range=930.;
		if (!ChooseIncline(Planet,Start,Forward,Range,Slope)) { return false; }
		Observer=Planet.GroundUnder(Start+Forward*424.+Planet.UpAt(Start).Cross(Forward)*526.);
	}
	else if (Stage<310)
	{
		const double Y=Stage==308 ? LowerWalk : UpperWalk;
		Start=Site->ToWorld({SpaceSaffron::StripX,Y,SpaceSaffron::Elevation(Y)});
		Forward=Site->ToWorldDirection({0.,Stage==308 ? 1. : -1.,0.});
		Observer=Site->ToWorld({-361.9,SpaceSaffron::LandingY,20.52});
		Range=(UpperWalk-LowerWalk)*100.;
	}
	else
	{
		Forward=Site->ToWorldDirection(FVector::ForwardVector);
		if (Stage>=320)
		{
			// Enter Valehaven's west road junction from the market.
			Start=Site->ToWorld({-12.60,0.,0.});
			Observer=Site->ToWorld({-1.75,.1,0.});
			Range=460.;
		}
		else if (Stage==311)
		{
			Start=Site->ToWorld({2.2,1.10,0.});
			Observer=Site->ToWorld({8.75,-.79,0.});
			Range=650.;
		}
		else if (Stage==312)
		{
			Start=Site->ToWorld({16.8,1.15,0.});
			Observer=Site->ToWorld({14.22,-1.45,0.});
		}
		else
		{
			Start=Site->ToWorld({4.4,1.88,0.});
			Observer=Site->ToWorld({8.95,-.06,0.});
			Range=880.;
		}
	}
	const FVector Up=Site ? Site->GetActorUpVector() : Planet.UpAt(Start);
	Base=FTransform(FRotationMatrix::MakeFromXZ(Forward,Up).ToQuat(),Start);
	const FVector Right=Base.GetUnitAxis(EAxis::Y);
	Heading=FVector::VectorPlaneProject(Start+Forward*(Stage==311 ? Range : 0.)-Observer,Up).GetSafeNormal();
	for (int32 I=0; I<Count; ++I)
	{
		const FVector At=Stage==321 && I ? Start+(Forward+Right)*Range : Start+Forward*(183.*I);
		const FVector Face=Stage==312 ? (Forward*(I ? -1. : 1.)+Right*(I ? .47 : .71)).GetSafeNormal()
			: Stage==321 && I ? -Right : Forward;
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags|=RF_Transient;
		auto* Person=Planet.GetWorld()->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(),At,Face.Rotation(),Params);
		if (!Person) { End(); return false; }
		FTrack& T=Track[I];
		T.Actor=Person;
		// Keep the live skeletal ticks. Only the decision where to go and
		// whom to talk to is supplied by the take rather than the schedule.
		Person->SetActorTickEnabled(false);
		Person->Site=Site;
		const FString Role=I || Stage==309 ? TEXT("colonist") : TEXT("worker");
		const uint32 Seed=1426u+137u*static_cast<uint32>(Id)+711u*I;
		uint32 Portrait=Seed;
		if (I)
		{
			const bool Upper=Track[0].Actor->UpperVoice();
			while (Portrait<Seed+20 && SpaceMetaHuman::UseUpperVoiceSet(Role,Portrait)==Upper) { ++Portrait; }
		}
		Person->Stand(Role,Seed,At,Face,Up,Site ? Site->PlaceIndex() : INDEX_NONE,true,Portrait);
		// Only these staged residents have their own tick disabled. The
		// game mode samples the completed pose and drives the next step.
		// Let it finish before either the body or its clothing can update.
		if (AGameModeBase* Director=Planet.GetWorld()->GetAuthGameMode())
		{
			Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
			Person->BodyMesh()->AddTickPrerequisiteActor(Director);
		}
		if (Stage>=320)
		{
			const FVector Crossing=Start+Forward*Range;
			Person->ErrandAt=I ? Start : Crossing+Right*(Stage==320 ? -Range : Range);
			Person->Way={Crossing,Person->ErrandAt};
			Person->bPavementRoute=true;
		}
		Person->SetNearFaceSlotIndex(I);
		Person->ReadyForCloseup(true);
		T.Csv=TEXT("frame,time,dt,root_x,root_y,root_z,grounded,matched,sequence,clip_time,overlay,overlay_weight");
		for (const TCHAR* Joint : {TEXT("hips"),TEXT("head"),TEXT("left"),TEXT("right"),TEXT("toe_l"),
			TEXT("toe_r"),TEXT("hand_l"),TEXT("hand_r"),TEXT("knee_l"),TEXT("knee_r")})
		{
			T.Csv+=FString::Printf(TEXT(",%s_x,%s_y,%s_z"),Joint,Joint,Joint);
		}
		T.Csv+=TEXT(",floor_l,floor_r,heel_floor_l,heel_floor_r,pose_time,speed,body_yaw,look_pitch,profile,footing_z,rise_rate")
			TEXT(",eye_x,eye_y,eye_z,attention,looking,look_yaw,fixation_x,fixation_z,balance,lean,speaking,jaw,glancing,turn_speed,scale,face_yaw");
		if (Stage>=320) { T.Csv+=TEXT(",preview,bank,twist,passing,torsion,spine_lean,spacing"); }
		T.Csv+=TEXT("\n");
	}
	return true;
}

ASpaceNpc* FSpaceResidentTake::Subject() const
{
	return Track[0].Actor.Get();
}

void FSpaceResidentTake::End()
{
	for (auto& T : Track)
	{
		if (auto* Person=T.Actor.Get())
		{
			if (Person->InDialogue()) { Person->EndDialogue(); }
			Person->EndStreetTalk();
			Person->Destroy();
		}
		T.Actor.Reset();
		T.Csv.Reset();
	}
}

void FSpaceResidentTake::Sample(FTrack& T, ASpaceNpc& Resident, const ASpaceCharacter& Walker, double Dt)
{
	const auto* Body=Resident.BodyMesh();
	const auto* Pose=Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!Pose || !Resident.IsMetaHumanBody()) { Failure=TEXT("no detailed resident"); return; }
	const FVector Root=Base.InverseTransformPosition(Resident.FloorPoint());
	const FVector Up=Base.GetUnitAxis(EAxis::Z);
	const FVector Front=Resident.GetActorForwardVector();
	const FVector Heading=Base.InverseTransformVectorNoScale(Front);
	const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(Heading.Y,Heading.X));
	const bool Profile=Pose->FootingFrame>0 && Pose->FootingFrame+1>=GFrameCounter;
	const USpaceAnimInstance::FSample* Clip=nullptr;
	for (const auto& Anim : Pose->BaseSamples)
	{
		if (Anim.Clip && (!Clip || Clip->Weight<Anim.Weight)) { Clip=&Anim; }
	}
	const bool Matched=Pose->bBpMotionMatchingActive;
	const FString Name=Matched ? Pose->BpMotionMatchedClipName.ToString() : Clip ? Clip->Clip->GetName() : TEXT("-");
	const auto& Layer=Pose->UpperBodySample;
	const FString Extra=Layer.Clip ? Layer.Clip->GetName() : TEXT("-");
	T.Csv+=FString::Printf(TEXT("%d,%.6f,%.6f,%.3f,%.3f,%.3f,%d,%d,%s,%.5f,%s,%.4f"),
		T.Samples,Duration+Dt,Dt,Root.X,Root.Y,Root.Z,!Pose->bInAir,Matched,*Name,Clip ? Clip->Time : 0.f,*Extra,Layer.Weight);
	const auto SampleJoint=[&](const FName Bone)
	{
		const FVector At=Body->GetSocketLocation(Bone);
		const FVector P=Base.InverseTransformPosition(At);
		if (P.ContainsNaN() || Body->GetBoneIndex(Bone)==INDEX_NONE) { Failure=TEXT("bad bone track"); }
		T.Csv+=FString::Printf(TEXT(",%.3f,%.3f,%.3f"),P.X,P.Y,P.Z);
		return At;
	};
	const FVector Hips=SampleJoint(TEXT("pelvis"));
	const FVector Head=SampleJoint(TEXT("head"));
	const FVector HeelL=SampleJoint(TEXT("foot_l")), HeelR=SampleJoint(TEXT("foot_r"));
	const FVector ToeL=SampleJoint(TEXT("ball_l")), ToeR=SampleJoint(TEXT("ball_r"));
	SampleJoint(TEXT("hand_l"));
	SampleJoint(TEXT("hand_r"));
	SampleJoint(TEXT("calf_l"));
	SampleJoint(TEXT("calf_r"));
	if (FVector::Distance(Hips,HeelL)>157. || FVector::Distance(Hips,HeelR)>157.) { Failure=TEXT("invalid leg length"); }

	// Independent ground truth for contact slip. Never read the profile
	// being tested to decide which toe or heel is on the floor.
	FCollisionQueryParams Query(TEXT("ResidentContact"),false,&Resident);
	Query.AddIgnoredActor(&Walker);
	for (FVector At : {ToeL,ToeR,HeelL,HeelR})
	{
		FHitResult Hit;
		if (Resident.GetWorld()->LineTraceSingleByChannel(Hit,At+Up*32.,At-Up*120.,ECC_Visibility,Query)
			&& Hit.ImpactNormal.Dot(Up)>.60)
		{
			T.Csv+=FString::Printf(TEXT(",%.3f"),Base.InverseTransformPosition(Hit.ImpactPoint).Z);
			++T.FloorHits;
		}
		else { T.Csv+=TEXT(","); }
	}
	// Record what the face rig actually did, independently of both
	// the chosen gaze target and the damped command driving the neck.
	FVector Eyes=Head+Up*5.;
	FString Observed;
	if (Stage>=311)
	{
		const auto* Face=SpaceMetaHuman::FindFaceComponent(&Resident);
		if (Face && Face->GetBoneIndex(TEXT("FACIAL_L_Eye"))>=0 && Face->GetBoneIndex(TEXT("FACIAL_R_Eye"))>=0)
		{
			const FVector L=Face->GetSocketLocation(TEXT("FACIAL_L_Eye"));
			const FVector R=Face->GetSocketLocation(TEXT("FACIAL_R_Eye"));
			const FVector Aim=FVector::CrossProduct(R-L,Up).GetSafeNormal();
			if (FVector::DistSquared((L+R)*.5,Eyes)<16.*16. && FVector::Dist(L,R)>2.5 && !Aim.IsNearlyZero())
			{
				Eyes=(L+R)*.5;
				Observed=FString::Printf(TEXT("%.3f"),FMath::RadiansToDegrees(FMath::Atan2(Aim.Dot(Up^Front),Aim.Dot(Front))));
				T.Eyes=true;
			}
		}
	}
	const auto& B=Pose->Bridge;
	const auto& Fix=Pose->Fixation;
	const auto& Shift=Pose->WeightShift.Pose;
	const bool Glance=B.Encounter.Remaining>0.f && B.bHasLookAtTarget;
	const FVector Eye=Base.InverseTransformPosition(Eyes);
	const double Look=FMath::RadiansToDegrees(Pose->DampedLookYawRad);
	T.Csv+=FString::Printf(TEXT(",%.6f,%.3f,%.3f,%.4f,%d,%.3f,%.3f,%.3f,%.3f,%.3f"),
		Duration,Pose->GroundVelocity.Size()*100.,Yaw,Pose->DampedLookPitchRad,Profile,
		Profile ? Pose->FootingCenterCm : 0.,Profile ? Pose->FootingRiseCmPerSec : 0.,Eye.X,Eye.Y,Eye.Z);
	T.Csv+=FString::Printf(TEXT(",%.3f,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%.3f,%d,%.3f,%.4f,%s"),
		B.Attention,B.bHasLookAtTarget,Look,Fix.Lateral,Fix.Height,Shift.Side,Shift.Forward,B.bIsSpeaking,
		B.Articulation.X,Glance,FMath::RadiansToDegrees(Pose->Address.Rate),Resident.GetActorScale3D().Z,*Observed);
	if (Stage>=320)
	{
		const auto& C=Pose->Corner;
		const double Turn=Stage==320 || &T==&Track[1] ? -1. : 1.;
		const double Ahead=FMath::RadiansToDegrees(C.Preview);
		const double Lean=FMath::RadiansToDegrees(-C.Bank);
		const double Twist=FMath::RadiansToDegrees(C.Shoulders);
		T.Bank=FMath::Max(T.Bank,Turn*Lean);
		T.Twist=FMath::Max(T.Twist,Turn*Twist);
		T.Preview=FMath::Max(T.Preview,Turn*Ahead);
		// Compare the pose command with independent joints of both shoulders.
		const FVector L=Body->GetSocketLocation(TEXT("upperarm_l"));
		const FVector R=Body->GetSocketLocation(TEXT("upperarm_r"));
		const FVector Side=Up.Cross(Front);
		const FVector Spine=(L+R)*.5-Hips;
		const double MeasuredTurn=FMath::RadiansToDegrees(FMath::Atan2((L-R).Dot(Front),(R-L).Dot(Side)));
		const double MeasuredBank=FMath::RadiansToDegrees(FMath::Atan2(Spine.Dot(Side),Spine.Dot(Up)));
		const bool Passing=Pose->Passer.Remaining>0. && B.bHasLookAtTarget && !Glance;
		if (Passing) { T.Checked+=Dt; }
		T.Csv+=FString::Printf(TEXT(",%.3f,%.3f,%.3f,%d,%.3f,%.3f,"),Ahead,Lean,Twist,Passing,MeasuredTurn,MeasuredBank);
		if (Stage==321)
		{
			const double Spacing=FVector::Dist(Track[1].Actor->FloorAt,Track[0].Actor->FloorAt);
			T.Csv+=FString::Printf(TEXT("%.3f"),Spacing);
		}
	}
	T.Csv+=TEXT("\n");
	++T.Samples;
	if (Matched || Clip) { ++T.BaseFrames; }
	if (Profile) { ++T.ProfileFrames; }
	T.Distance=Root.X;
	T.Rise=Root.Z;
	T.Turn=FMath::Max(T.Turn,FMath::Abs(Yaw));
	T.Jaw=FMath::Max(T.Jaw,static_cast<double>(B.Articulation.X));
	T.Timed|=B.bIsSpeaking && Resident.HasTimedVoice();
	T.Mouth|=Fix.Height< -5. && !B.bIsSpeaking;
	T.Balance=FMath::Max(T.Balance,FMath::Abs(Shift.Side));
	T.SightFixes=FMath::Max(T.SightFixes,static_cast<int32>(Fix.Count));
	T.Seen|=Resident.HasVisibleAppearance(.48f);
	T.Look=FMath::Max(T.Look,FMath::Abs(Look));
	if (Glance) { T.Glance+=Dt; }
	if (Stage==313 && Root.X>649.)
	{
		T.Released|=!Glance && T.Glance>.12;
		T.Residual=FMath::Max(T.Residual,FMath::Abs(Look));
	}
}

void FSpaceResidentTake::Compose(ACameraActor& Camera, ASpaceCharacter& Walker, ASpaceNpc& Resident, double Dt) const
{
	ASpaceCharacter::FCommands Look;
	const FVector Up=Base.GetUnitAxis(EAxis::Z);
	if (Stage==313)
	{
		// Use the ordinary first-person turn input to return a glance.
		const FVector Ray=(Resident.TalkPoint()-Walker.InteractionHeadCm()).GetSafeNormal();
		const FVector Front=FVector::VectorPlaneProject(Walker.LookDirection(),Up).GetSafeNormal();
		const double Yaw=FMath::Atan2(Ray.Dot(Up^Front),Ray.Dot(Front));
		const double Pitch=FMath::Asin(FMath::Clamp(Ray.Dot(Up),-1.,1.));
		Look.YawRad=FMath::Clamp(Yaw,-3.4*Dt,3.4*Dt);
		Look.PitchRad=FMath::Clamp(Pitch-Walker.LookPitchRad(),-2.*Dt,2.*Dt);
		Walker.Script=Look;
		return;
	}
	Walker.Script=Look;
	SpaceReviewCamera::Track(Camera, Resident,
		[Up,Basis=Base,Id=Stage,Time=Duration,StoppedAt=Stop,Grade=Slope,Partner=Track[1].Actor](ACameraActor& View, ASpaceNpc& Lead)
	{
		// Move the rail independently of the capsule's vertical correction.
		const FVector Root=Basis.InverseTransformPosition(Lead.FloorPoint());
		FVector Pivot(Root.X,Root.Y,92.+Grade*Root.X);
		FVector Eye=Pivot+FVector(169.,295.,48.);
		double Fov=65.;
		if (Id<310)
		{
			const double Sign=Id==308 ? 1. : -1.;
			const double Y=Id==308 ? LowerWalk : UpperWalk;
			Pivot.Z+=100.*(SpaceSaffron::Elevation(Y+Sign*Root.X*.01)-SpaceSaffron::Elevation(Y));
			Eye=Pivot+FVector(-Sign*302.,-Sign*126.,30.);
			Fov=70.;
		}
		if (Id==311)
		{
			const double Closer=StoppedAt<0. ? 0. : FMath::SmoothStep(0.,1.85,Time-StoppedAt);
			Pivot.Z+=44.*Closer;
			// The listener stands to the left of the walk. Pass inside
			// their shoulder, then ease around to see the speaker's face.
			const double Angle=-.31-.51*Closer;
			Eye=Pivot+FVector(FMath::Cos(Angle),FMath::Sin(Angle),0.)*(352.-151.*Closer)+FVector(0.,0.,35.-20.*Closer);
			Fov=63.-6.*Closer;
		}
		if (Id==312)
		{
			Pivot=FVector(91.5,0.,131.);
			Eye=Pivot+FVector(54.*FMath::Sin(.28*Time),341.,21.);
			Fov=52.;
		}
		if (Id==320)
		{
			Eye=Pivot+FVector(172.,-252.,43.);
		}
		if (Id==321)
		{
			if (!Partner.IsValid()) { return; }
			const FVector Other=Basis.InverseTransformPosition(Partner->FloorPoint());
			Pivot=(Root+Other)*.5+FVector(0.,0.,92.);
			const double Distance=352.+.626*FVector::Dist2D(Root,Other);
			Eye=Pivot+FVector(FMath::Cos(.51),-FMath::Sin(.51),0.)*Distance+FVector(0.,0.,65.);
		}
		const FVector Lens=Basis.TransformPosition(Eye);
		View.SetActorLocationAndRotation(Lens,FRotationMatrix::MakeFromXZ(Basis.TransformPosition(Pivot)-Lens,Up).ToQuat());
		View.GetCameraComponent()->SetFieldOfView(static_cast<float>(Fov));
	});
}

void FSpaceResidentTake::RoundCorner(double Dt)
{
	bool Complete=true;
	for (int32 I=0; I<Count; ++I)
	{
		auto& T=Track[I];
		auto& Person=*T.Actor.Get();
		double Walk=0.;
		FVector Look=Person.Facing;
		if (Duration>.35 && !T.Arrived)
		{
			const FVector Before=Person.FloorAt;
			Walk=138.+9.*I;
			const bool Moving=Person.WalkPavement(Dt,Walk,Look);
			T.Travel+=FVector::Dist(Before,Person.FloorAt);
			T.Gap=FVector::VectorPlaneProject(Person.FloorAt-Person.ErrandAt,Person.Up).Size();
			if (!Moving)
			{
				if (T.Gap>1.1) { Failure=TEXT("pavement route blocked"); return; }
				T.Arrived=true;
			}
		}
		Complete&=T.Arrived;
		Person.Present(Dt,Walk,Walk>0. ? Person.MoveDir : FVector::ZeroVector,Look,false);
		if (Count==2)
		{
			Closest=FMath::Min(Closest,FVector::Dist(Person.FloorAt,Track[1-I].Actor->FloorAt));
		}
	}
	if (Complete && Stop<0.) { Stop=Duration; }
	Finished=Stop>=0. && Duration-Stop>.78;
}

void FSpaceResidentTake::Step(ASpaceCharacter& Walker, ACameraActor& Camera, const FString& Folder, double Dt, bool Record)
{
	if (Done() || Dt<=0.) { return; }
	bool EveryoneReady=true;
	for (int32 I=0; I<Count; ++I)
	{
		FTrack& T=Track[I];
		auto* Person=T.Actor.Get();
		if (!Person) { Failure=TEXT("resident removed"); return; }
		Person->NearCm=FVector::Dist(Walker.GetActorLocation(),Person->GetActorLocation());
		if (!T.Placed)
		{
			FVector Ground;
			if (Person->FloorUnder(Person->FloorAt,Ground,true)
				&& FMath::Abs((Ground-Person->FloorAt).Dot(Person->Up))<32.)
			{
				Person->Place(Ground,Person->Facing);
				T.Placed=true;
			}
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		EveryoneReady &= T.Placed && Person->HasAppearance();
	}
	auto& Lead=*Track[0].Actor.Get();
	auto* Peer=Track[1].Actor.Get();
	if (EveryoneReady) { Ready+=Dt; }
	if (!Record || Ready<.32)
	{
		for (int32 I=0; I<Count; ++I)
		{
			auto& Person=*Track[I].Actor.Get();
			if (Person.HasAppearance()) { Person.Present(Dt,0.,FVector::ZeroVector,Person.Facing,false); }
		}
		Compose(Camera,Walker,Lead,Dt);
		return;
	}

	// Capture last tick's complete component-space pose before moving its
	// root. The next sample is separated by this tick's measured delta.
	for (int32 I=0; I<Count; ++I) { Sample(Track[I],*Track[I].Actor.Get(),Walker,Dt); }
	if (Done()) { return; }
	Duration+=Dt;
	const FVector Forward=Base.GetUnitAxis(EAxis::X);
	if (Stage>=320) { RoundCorner(Dt); }
	else if (Peer)
	{
		if (!Lead.InStreetTalk())
		{
			Lead.bThere=Peer->bThere=true;
			if (!Lead.WatchNeighbour(Peer) || !Peer->WatchNeighbour(&Lead)) { Failure=TEXT("no partners"); return; }
		}
		if (Exchange.Advance(Dt))
		{
			const FString Line(SpaceStreet::Stories[1].Lines[Exchange.Line]);
			Exchange.Length=Track[Exchange.Speaker()].Actor->PlayStreetLine(Line,Line.EndsWith(TEXT("?")));
			if (Exchange.Length<=0.) { Failure=TEXT("missing turn"); return; }
		}
		Lead.RespondToNeighbour(Exchange.Speaker()==1 ? Exchange.Response() : 0.);
		Peer->RespondToNeighbour(Exchange.Speaker()==0 ? Exchange.Response() : 0.);
		Finished=Exchange.Finished;
	}
	else
	{
		const double Left=Range-Track[0].Distance;
		if (Stop<0. && Left<=1.8)
		{
			Stop=Duration;
			if (Stage==311) { Lead.ContinueGreeting(); }
		}
		Speed=0.;
		if (Stop<0. && Duration>.35)
		{
			const double Cruise=Stage==309 ? 164. : Stage==310 ? 174. : 139.;
			const double Drive=Cruise*FMath::SmoothStep(.35,.77,Duration);
			const double Pace=FMath::Min3(Drive,FMath::Sqrt(780.*Left),Left/Dt);
			// Real capsule and ledge tests for every step, even following
			// a slow frame. The observer never teleports a blocked actor.
			const int32 Steps=FMath::Clamp(FMath::CeilToInt(Pace*Dt/5.),1,16);
			const FVector Before=Lead.FloorAt;
			for (int32 I=0; I<Steps; ++I)
			{
				if (!Lead.Advance(Forward,Pace,Dt/Steps)) { break; }
			}
			Speed=FVector::VectorPlaneProject(Lead.FloorAt-Before,Lead.Up).Size()/Dt;
			if (FMath::Abs(Base.InverseTransformPosition(Lead.FloorAt).Y)>89.) { Failure=TEXT("blocked route"); }
		}
		if (Stop>=0. && Stage==311)
		{
			if (VoiceEnd<0. && Duration-Stop>1.05)
			{
				Lead.RespondToPlayer(SpaceStreet::Stories[0].Invitation,ESpaceConversationMood::Cheerful,true);
				VoiceEnd=Duration+Lead.ReplyLength;
			}
			Finished=VoiceEnd>=0. && Duration>VoiceEnd+1.27;
		}
		else if (Stop>=0.) { Finished=Duration-Stop>.79; }
	}
	for (int32 I=0; I<Count && Stage<320; ++I)
	{
		auto& Person=*Track[I].Actor.Get();
		if (Person.InFocus() || Person.InStreetTalk()) { Person.ReplyElapsed+=static_cast<float>(Dt); }
		const FVector Look=Peer ? Track[1-I].Actor->TalkPoint()-Person.GetActorLocation()
			: Person.InDialogue() ? Walker.InteractionHeadCm()-Person.GetActorLocation() : Forward;
		Person.Present(Dt,Speed,Speed>0. ? Person.MoveDir : FVector::ZeroVector,Look,false);
	}
	Compose(Camera,Walker,Lead,Dt);
	if (Stills && !Captured && !Done() && !FScreenshotRequest::IsScreenshotRequested())
	{
		const bool Moment=Stage>=320 ? Track[0].Travel>(Stage==320 ? 429. : 352.)
			: Stage<=310 ? Track[0].Distance>(Stage<310 ? 476. : 387.)
			: Stage==311 ? VoiceEnd>0. && Lead.ReplyElapsed>1.06
			: Stage==312 ? Exchange.Line==1 && Exchange.Elapsed>.58 : Track[0].Glance>.43;
		if (Moment)
		{
			FScreenshotRequest::RequestScreenshot(Folder / FString::Printf(TEXT("resident_%d.png"),Stage),false,false);
			Captured=true;
		}
	}
}

bool FSpaceResidentTake::Report(const FString& Folder, FString& Note) const
{
	const FTrack& A=Track[0];
	IFileManager::Get().MakeDirectory(*Folder,true);
	bool Pass=Finished && Failure.IsEmpty();
	const bool Natural=!FParse::Param(FCommandLine::Get(),TEXT("LegacyResidentAttention"));
	const bool Grade=SpaceResidentStride::Enabled();
	const bool Predict=Natural && SpaceAttention::WalkingTurns();
	for (int32 I=0; I<Count; ++I)
	{
		const auto& T=Track[I];
		const FString Path=Folder / FString::Printf(TEXT("%s_%d.csv"),I ? TEXT("partner") : TEXT("motion"),Stage);
		const bool Saved=FFileHelper::SaveStringToFile(T.Csv,*Path,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		Pass&=Saved && T.Seen && T.Samples>35 && T.BaseFrames>.83*T.Samples && T.FloorHits>2*T.Samples;
		if (Stage==311 || Stage==312)
		{
			Pass&=T.Timed && T.Jaw>.08 && T.Eyes && (!Natural ||
				(T.SightFixes>=2 && T.Balance>.43 && (Stage==311 || T.Mouth)));
		}
		if (Stage>=320)
		{
			Pass&=T.Arrived && T.Gap<=1.1 && T.Travel>746. && T.Travel<1206.
				&& (!Predict || (T.Preview>3. && T.Bank>1.1 && T.Bank<5. && T.Twist>1.));
		}
	}
	if (Stage==321)
	{
		Pass&=Closest>=55.99 && Closest<165. && (!Predict || FMath::Max(A.Checked,Track[1].Checked)>.12);
	}
	if (Stage<320 && Stage!=312) { Pass&=A.Distance>=Range-8.; }
	if (Stage<310)
	{
		Pass&=(Stage==308 ? A.Rise : -A.Rise)>540. && (!Grade || A.ProfileFrames>.28*A.Samples);
	}
	if (Stage==310) { Pass&=A.Rise>11. && (!Grade || A.ProfileFrames>.15*A.Samples); }
	if (Stage==311) { Pass&=A.Turn>53. && A.Turn<123. && A.Look>8.; }
	if (Stage==313) { Pass&=A.Glance>.16 && A.Glance<2.45 && A.Released && A.Look>9. && (!Natural || A.Residual<8.); }
	Note=FString::Printf(TEXT("resident=%d frames=%d profile=%d walk=%.0fcm rise=%.1fcm body=%.1fdeg look=%.1fdeg")
		TEXT(" glance=%.2fs exit=%.1fdeg shift=%.2fcm fixes=%d jaw=%.2f timed=%d eyes=%d"),
		Pass,A.Samples,A.ProfileFrames,A.Distance,A.Rise,A.Turn,A.Look,A.Glance,A.Residual,A.Balance,A.SightFixes,A.Jaw,A.Timed,A.Eyes);
	if (Stage>=320)
	{
		Note+=FString::Printf(TEXT(" travel=%.1fcm gap=%.2fcm preview=%.1fdeg lean=%.2fdeg twist=%.2fdeg"),
			A.Travel,A.Gap,A.Preview,A.Bank,A.Twist);
		if (Count==2)
		{
			const auto& Other=Track[1];
			Note+=FString::Printf(TEXT(" peer=%.1fcm gap=%.2fcm preview=%.1fdeg lean=%.2fdeg twist=%.2fdeg")
				TEXT(" spacing=%.1fcm passing=%.2f/%.2fs"),Other.Travel,Other.Gap,Other.Preview,Other.Bank,
				Other.Twist,Closest,A.Checked,Other.Checked);
		}
	}
	else if (Count==2)
	{
		const auto& B=Track[1];
		Note+=FString::Printf(TEXT(" partner fixes=%d shift=%.2f jaw=%.2f timed=%d eyes=%d mouth=%d/%d"),
			B.SightFixes,B.Balance,B.Jaw,B.Timed,B.Eyes,A.Mouth,B.Mouth);
	}
	if (!Failure.IsEmpty()) { Note+=TEXT(" ")+Failure; }
	else if (!Finished) { Note+=Ready<.32 ? TEXT(" waiting for floor/appearance") : TEXT(" timed out"); }
	return Pass;
}
