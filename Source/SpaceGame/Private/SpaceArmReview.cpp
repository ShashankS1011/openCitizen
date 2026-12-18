#include "SpaceArmReview.h"

#include "SpaceShoulderRig.h"
#include "SpaceSite.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/FileHelper.h"

bool FSpaceArmReview::Enabled()
{
	static const bool bEnabled = FParse::Param(FCommandLine::Get(),TEXT("ArmReview"));
	return bEnabled;
}

void FSpaceArmReview::Measure(int32 Id, double Time, double Dt, const USkeletalMeshComponent* Body)
{
	const auto* Garment = SpaceShoulders::Garment(Body);
	if (!Garment || !Garment->GetSkeletalMeshAsset() || !Body->GetSkeletalMeshAsset()) { return; }
	static const FName Bones[] =
	{
		TEXT("pelvis"),TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05"),
		TEXT("thigh_l"),TEXT("thigh_r"),TEXT("clavicle_l"),TEXT("upperarm_l"),TEXT("lowerarm_l"),TEXT("hand_l"),
		TEXT("clavicle_r"),TEXT("upperarm_r"),TEXT("lowerarm_r"),TEXT("hand_r")
	};
	static const FName Digits[] =
	{
		TEXT("thumb_01_l"),TEXT("index_02_l"),TEXT("middle_02_l"),TEXT("ring_02_l"),TEXT("pinky_02_l"),
		TEXT("thumb_01_r"),TEXT("index_02_r"),TEXT("middle_02_r"),TEXT("ring_02_r"),TEXT("pinky_02_r")
	};
	const auto& DriverPose = Body->GetComponentSpaceTransforms();
	const auto& SurfacePose = Garment->GetComponentSpaceTransforms();
	const FTransform* Joint[UE_ARRAY_COUNT(Bones)];
	double Drift = 0.;
	for (int32 I=0; I<static_cast<int32>(UE_ARRAY_COUNT(Bones)); ++I)
	{
		const int32 Surface = Garment->GetBoneIndex(Bones[I]);
		const int32 Driver = Body->GetBoneIndex(Bones[I]);
		if (!DriverPose.IsValidIndex(Driver) || !SurfacePose.IsValidIndex(Surface)) { return; }
		Joint[I] = &SurfacePose[Surface];
		Drift = FMath::Max(Drift,FVector::Distance(DriverPose[Driver].GetLocation(),Joint[I]->GetLocation()));
	}
	if (Stage!=Id)
	{
		Stage=Id;
		Csv=TEXT("time,dt,actor,driver,garment,lod,enabled,span_cm,elbows_cm,wrists_cm,drift_cm");
		for (const auto& Bone : Bones)
		{
			const FString Prefix = Bone.ToString().ToLower();
			for (const TCHAR* Field : {TEXT("x"),TEXT("y"),TEXT("z"),TEXT("qx"),TEXT("qy"),TEXT("qz"),TEXT("qw")})
			{
				Csv.Appendf(TEXT(",%s_%s"),*Prefix,Field);
			}
		}
		Csv += TEXT(",natural_swing");
		for (FName Digit : Digits)
		{
			Csv.Appendf(TEXT(",%s_flex_deg"),*Digit.ToString().ToLower());
		}
		Csv += TEXT(",case_prop,case_left_cm,case_right_cm,case_thumb_up\n");
	}
	const auto Gap = [&](int32 I) { return FVector::Distance(Joint[I]->GetLocation(),Joint[I+4]->GetLocation()); };
	const double Span = Gap(9);
	Csv.Appendf(TEXT("%.5f,%.5f,%u,%s,%s,%d,%d,%.3f,%.3f,%.3f,%.4f"),Time,Dt,Body->GetUniqueID(),
		*Body->GetSkeletalMeshAsset()->GetName(),*Garment->GetSkeletalMeshAsset()->GetName(),Garment->GetPredictedLODLevel(),
		SpaceShoulders::Enabled(),Span,Gap(10),Gap(11),Drift);
	for (const FTransform* Transform : Joint)
	{
		const FVector P = Transform->GetLocation();
		const FQuat R = Transform->GetRotation();
		Csv.Appendf(TEXT(",%.4f,%.4f,%.4f,%.7f,%.7f,%.7f,%.7f"),P.X,P.Y,P.Z,R.X,R.Y,R.Z,R.W);
	}
	// Sample the visible fingers relative to their parent, so turning a
	// palm over or tilting the whole body does not count as a curl.
	Csv.Appendf(TEXT(",%d"),SpaceShoulders::NaturalSwing());
	for (FName Digit : Digits)
	{
		const int32 Bone=Garment->GetBoneIndex(Digit);
		const int32 Parent=Garment->GetBoneIndex(Garment->GetParentBone(Digit));
		if (!SurfacePose.IsValidIndex(Bone) || !SurfacePose.IsValidIndex(Parent))
		{
			Csv+=TEXT(",");
			continue;
		}
		const FVector Axis=SurfacePose[Parent].InverseTransformVectorNoScale(SurfacePose[Bone].GetRotation().GetAxisX());
		Csv.Appendf(TEXT(",%.2f"),-FMath::RadiansToDegrees(FMath::Atan2(Axis.Y,Axis.X)));
	}

	// Measure both hands against the *rendered* case, independent of any
	// targets recorded by the pose solver. Missing contacts stay blank.
	const ASpaceNpc* Resident=Cast<ASpaceNpc>(Body->GetOwner());
	const FName Prop=Resident ? Resident->GetActiveHeldPropId() : FName();
	const UStaticMeshComponent* Box=Resident ? Resident->GetHeldPropMeshComponent() : nullptr;
	static const FName Small(TEXT("prop_cargo_crate_small")), Large(TEXT("prop_cargo_crate"));
	if ((Prop==Small || Prop==Large) && Box && Box->IsVisible() && Box->GetStaticMesh())
	{
		const FTransform& World=Garment->GetComponentTransform();
		const FTransform& Case=Box->GetComponentTransform();
		const FTransform L=*Joint[11]*World, R=*Joint[15]*World;
		const FVector Left=L.TransformPosition(SpaceMetaHuman::CanonicalHandGripInHandL().GetLocation());
		const FVector Right=R.TransformPosition(SpaceMetaHuman::CanonicalHandGripInHandR().GetLocation());
		const FVector Rear=Prop==Small ? FVector(2./.32,-90.,48.) : FVector(2.5/.36,-90.,14./.29);
		Csv.Appendf(TEXT(",%s,%.4f,%.4f,%.4f\n"),*Prop.ToString(),
			FVector::Distance(Left,Case.TransformPosition(FVector(0.,95.,48.))),
			FVector::Distance(Right,Case.TransformPosition(Rear)),
			-L.GetRotation().GetAxisZ().Dot(Case.GetRotation().GetAxisZ()));
	}
	else { Csv+=TEXT(",,,,\n"); }
	++Samples;
	MinSpan = FMath::Min(MinSpan,Span);
	MaxSpan = FMath::Max(MaxSpan,Span);
	MaxDrift = FMath::Max(MaxDrift,Drift);
}

void FSpaceArmReview::Save(int32 Id, const FString& Folder)
{
	if (Id==Stage && Samples>0)
	{
		const FString File = Folder / FString::Printf(TEXT("arms_%d.csv"),Id);
		const bool Saved = FFileHelper::SaveStringToFile(Csv,*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		UE_LOG(LogTemp,Display,TEXT("[arm-review] #%d samples=%d span=%.2f..%.2f cm max-driver-gap=%.3f cm saved=%d"),
			Id,Samples,MinSpan,MaxSpan,MaxDrift,Saved);
	}
	*this={};
}
