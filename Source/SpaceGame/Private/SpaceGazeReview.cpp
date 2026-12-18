#include "SpaceGazeReview.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceFaceAnimInstance.h"
#include "SpaceMetaHuman.h"
#include "SpaceSite.h"

bool FSpaceGazeReview::Enabled()
{
	static const bool bEnabled = FParse::Param(FCommandLine::Get(),TEXT("GazeReview"));
	return bEnabled;
}

void FSpaceGazeReview::Measure(const int32 Id, const double Time, const double Dt, ASpaceNpc* Speaker,
	const APlayerController* Player, const bool Reading, const bool Service)
{
	if (!IsValid(Speaker)) { return; }
	const auto* Face = SpaceMetaHuman::FindFaceComponent(Speaker);
	const auto* Rig = Face ? Cast<USpaceFaceAnimInstance>(Face->GetAnimInstance()) : nullptr;
	const auto* Mesh = Speaker->BodyMesh();
	const auto* Body = Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
	if (!Rig || !Body || !Face->GetSkeletalMeshAsset()) { return; }
	if (Stage != Id)
	{
		Stage = Id;
		Csv = TEXT("time,dt,actor,mesh,lod,focused,solved,speaking,reading,service,game,voice_time,blink,jaw,brow,glance,")
			TEXT("range_cm,vergence_deg,goal_deg,left_deg,left_yaw,left_pitch,left_camera,left_lid_cm,")
			TEXT("right_deg,right_yaw,right_pitch,right_camera,right_lid_cm,")
			TEXT("left_view_lid_cm,right_view_lid_cm,left_brow_cm,right_brow_cm,mouth_cm,turn_gap,throw_time\n");
	}
	static const FName Eyes[] = {TEXT("FACIAL_L_Eye"),TEXT("FACIAL_R_Eye")};
	static const FName Pupils[] = {TEXT("FACIAL_L_Pupil"),TEXT("FACIAL_R_Pupil")};
	static const FName Upper[] = {TEXT("FACIAL_L_EyelidUpperA2"),TEXT("FACIAL_R_EyelidUpperA2")};
	static const FName Lower[] = {TEXT("FACIAL_L_EyelidLowerA2"),TEXT("FACIAL_R_EyelidLowerA2")};
	static const FName Brow[] = {TEXT("FACIAL_L_ForeheadMid"),TEXT("FACIAL_R_ForeheadMid")};
	static const FName Corners[] = {TEXT("FACIAL_L_LipCorner"),TEXT("FACIAL_R_LipCorner")};
	double Visible[2]{-1.,-1.}, Arch[2]{-1.,-1.};
	FVector Centre[2], Axis[2], Aim[2];
	bool Valid = true;
	for (int32 I=0; I<2; ++I)
	{
		if (Face->GetBoneIndex(Eyes[I]) == INDEX_NONE || Face->GetBoneIndex(Pupils[I]) == INDEX_NONE) { return; }
		Centre[I] = Face->GetSocketLocation(Eyes[I]);
		const FVector Delta = Face->GetSocketLocation(Pupils[I]) - Centre[I];
		const double Length = Delta.Size();
		Valid &= Length > .66 && Length < 1.85;
		Axis[I] = Delta.GetSafeNormal();
		Aim[I] = (Rig->FocusWorldCm - Centre[I]).GetSafeNormal();
	}
	const auto Angle = [](const FVector& A, const FVector& B)
	{
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(A.Dot(B),-1.,1.)));
	};
	const FVector Across = Centre[1] - Centre[0];
	Valid &= Across.Size() > 4. && Across.Size() < 8.5;
	const FVector Mid = (Centre[0] + Centre[1])*.5;
	const auto& B = Body->Bridge;
	const FString Name = Face->GetSkeletalMeshAsset()->GetName();
	Csv.Appendf(TEXT("%.5f,%.5f,%u,%s,%d,%d,%d,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f"),
		Time,Dt,Speaker->GetUniqueID(),*Name,Face->GetPredictedLODLevel(),Rig->bFocused,Rig->bCurrentHeadSolved,
		Rig->bIsSpeaking,Reading,Service,B.RoundHand.Active,B.ReplyTime,Rig->BpBlinkAlpha,Rig->BpJawOpenAlpha,
		Rig->AccentBrow,Rig->FocusRelease,Rig->bFocused ? FVector::Distance(Mid,Rig->FocusWorldCm) : -1.,
		Valid ? Angle(Axis[0],Axis[1]) : -1.,Rig->bFocused ? Angle(Aim[0],Aim[1]) : -1.);

	const FVector Up = Speaker->GetActorUpVector();
	for (int32 I=0; I<2; ++I)
	{
		if (!Valid) { Csv += TEXT(",,,,,"); continue; }
		const FVector LocalRight = Up.Cross(Aim[I]).GetSafeNormal();
		const FVector LocalUp = Aim[I].Cross(LocalRight);
		const auto Offset = [&](const FVector& Basis)
		{
			return FMath::RadiansToDegrees(FMath::Atan2(Axis[I].Dot(Basis),Axis[I].Dot(Aim[I])));
		};
		const double Lens = Player && Player->PlayerCameraManager
			? Angle(Axis[I],(Player->PlayerCameraManager->GetCameraLocation()-Centre[I]).GetSafeNormal()) : -1.;
		double Aperture = -1.;
		if (Face->GetBoneIndex(Upper[I]) != INDEX_NONE && Face->GetBoneIndex(Lower[I]) != INDEX_NONE)
		{
			const FVector Lid = Face->GetSocketLocation(Upper[I])-Face->GetSocketLocation(Lower[I]);
			Aperture = Lid.Dot(Axis[I].Cross(Across).GetSafeNormal());
			if (Player && Player->PlayerCameraManager)
			{
				const FVector Viewer = Player->PlayerCameraManager->GetCameraLocation()-Centre[I];
				Visible[I] = Lid.Dot(Viewer.Cross(Across).GetSafeNormal());
			}
		}
		if (Face->GetBoneIndex(Brow[I]) != INDEX_NONE) { Arch[I] = FVector::Distance(Face->GetSocketLocation(Brow[I]),Centre[I]); }
		if (Rig->bFocused)
		{
			Csv.Appendf(TEXT(",%.3f,%.3f,%.3f"), Angle(Axis[I],Aim[I]),Offset(LocalRight),Offset(LocalUp));
		}
		else { Csv += TEXT(",,,"); }
		Csv.Appendf(TEXT(",%.3f,%.4f"),Lens,Aperture);
	}
	const double Width = Face->GetBoneIndex(Corners[0]) >= 0 && Face->GetBoneIndex(Corners[1]) >= 0
		? FVector::Distance(Face->GetSocketLocation(Corners[0]),Face->GetSocketLocation(Corners[1])) : -1.;
	Csv.Appendf(TEXT(",%.4f,%.4f,%.4f,%.4f,%.4f,"),Visible[0],Visible[1],Arch[0],Arch[1],Width);
	if (Rig->DialogueTurn.Time >= 0.f) { Csv.Appendf(TEXT("%.4f"),Rig->DialogueTurn.Gap); }
	Csv += TEXT(",");
	if (B.RoundHand.Active) { Csv.Appendf(TEXT("%.4f"),B.RoundHand.Seconds); }
	Csv += TEXT("\n");
}

void FSpaceGazeReview::Save(int32 Id, const FString& Folder)
{
	if (Stage == Id && !Csv.IsEmpty())
	{
		const FString Path = Folder / FString::Printf(TEXT("gaze_%d.csv"),Id);
		if (!FFileHelper::SaveStringToFile(Csv,*Path,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
		{
			UE_LOG(LogTemp, Warning, TEXT("[gaze] Unable to save %s"), *Path);
		}
	}
	Stage = INDEX_NONE;
	Csv.Reset();
}
