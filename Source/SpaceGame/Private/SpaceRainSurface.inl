// Included in FSpacePrecipitation. Reuse the roof probes to project a single
// local decal over exposed steps, benches, roofs and pavement. The terrain
// already handles precipitation in its own material. Avoid reassigning MIDs
// on every street module or running a second scene capture.
TWeakObjectPtr<UDecalComponent> Surface;
TWeakObjectPtr<UTexture2D> Survey;
TWeakObjectPtr<UMaterialInstanceDynamic> Finish;
FIntPoint SurveyCell = FIntPoint(MAX_int32, MAX_int32);
double NextSurvey = 0.;
int32 HardSurfaces = 0;
bool bSurfaceMissing = false;

void EndSurvey()
{
	if (Surface.IsValid() && Surface->IsVisible()) { Surface->SetVisibility(false); }
	HardSurfaces = 0;
}

bool CreateSurvey()
{
	if (Surface.IsValid() && Survey.IsValid() && Finish.IsValid()) { return true; }
	if (bSurfaceMissing || !Mesh.IsValid()) { return false; }
	bSurfaceMissing = true;
	UMaterialInterface* WetLook = LoadWeatherAsset<UMaterialInterface>(TEXT("M_WeatheredSurfaces"));
	if (!WetLook) { return false; }
	AActor* Owner = Mesh->GetOwner();
	UDecalComponent* Coat = NewObject<UDecalComponent>(Owner);
	Coat->SetMobility(EComponentMobility::Movable);
	Coat->DecalSize = FVector(1450., 1570., 1570.);
	Coat->SetFadeScreenSize(0.f);
	Coat->SetSortOrder(12);
	Coat->SetVisibility(false);
	UMaterialInstanceDynamic* Dynamic = UMaterialInstanceDynamic::Create(WetLook, Coat);
	if (!Dynamic) { return false; }
	UTexture2D* Field = UTexture2D::CreateTransient(Columns, Columns, PF_G32R32F);
	if (!Field) { return false; }
	Field->SRGB = false;
	Field->NeverStream = true;
	Field->Filter = TF_Nearest;
	Field->UpdateResource();
	Dynamic->SetTextureParameterValue(TEXT("CoverTexture"), Field);
	Coat->SetDecalMaterial(Dynamic);
	Coat->RegisterComponent();
	Survey = Field;
	Finish = Dynamic;
	Surface = Coat;
	bSurfaceMissing = false;
	return true;
}

void UpdateSurvey(bool bReset)
{
	static const bool bDisabled = FParse::Param(FCommandLine::Get(), TEXT("NoSurfaceWater"));
	if (bDisabled || Speed > 45. || Ground.film + Ground.frost < .025 ||
		(EyeM.z - Floor > 145.) || FSpaceOptions::Get().Detail == 0)
	{
		EndSurvey();
		return;
	}
	const FIntPoint At = CellOf(EyeM);
	if (!bReset && NextSurvey > Time && SurveyCell == At) { return; }
	if (bReset || NextSurvey <= Time) { NextSurvey = Time + .113; }
	SurveyCell = At;
	FVector2f Data[Columns * Columns];
	HardSurfaces = 0;
	for (int32 J = 0; J < Columns; ++J)
	{
		for (int32 I = 0; I < Columns; ++I)
		{
			const FIntPoint XY(At.X+I-Centre, At.Y+J-Centre);
			const FColumn& Sample = Column(XY);
			const bool bExposed = Sample.Cell == XY && Sample.Expiry + .38 >= Time && Sample.bHard
				&& FMath::Abs(Sample.Top - EyeM.z) < 13.8;
			Data[J * Columns + I] = FVector2f(static_cast<float>(Sample.Top), bExposed ? 1.f : 0.f);
			HardSurfaces += bExposed ? 1 : 0;
		}
	}
	if (!HardSurfaces || !CreateSurvey()) { EndSurvey(); return; }

	// The render thread owns the copy until the transfer completes. A static
	// region remains valid even if a transfer finishes after level teardown.
	static const FUpdateTextureRegion2D Whole(0, 0, 0, 0, Columns, Columns);
	auto* Copy = static_cast<uint8*>(FMemory::Malloc(sizeof(Data)));
	FMemory::Memcpy(Copy, Data, sizeof(Data));
	Survey->UpdateTextureRegions(0, 1, &Whole, Columns * sizeof(FVector2f), sizeof(FVector2f), Copy,
		[](uint8* Bytes, const FUpdateTextureRegion2D*) { FMemory::Free(Bytes); });

	const FVector3f High(Origin);
	const FVector3f Low(Origin - FVector(High));
	auto SetAxis = [this](FName Name, const FVector3f& Axis)
	{
		Finish->SetVectorParameterValue(Name, FLinearColor(Axis.X, Axis.Y, Axis.Z, 1.f));
	};
	SetAxis(TEXT("GroundUp"), FVector3f(Up));
	SetAxis(TEXT("GroundEast"), FVector3f(East));
	SetAxis(TEXT("GroundNorth"), FVector3f(North));
	SetAxis(TEXT("SurveyOrigin"), High);
	SetAxis(TEXT("SurveyResidual"), Low);
	SetAxis(TEXT("Survey"), FVector3f(At.X*Step, At.Y*Step, Step));
	const FVector CentreCm = Origin + (East * (At.X*Step) + North * (At.Y*Step) + Up*EyeM.z)*100.;
	Surface->SetWorldLocationAndRotation(CentreCm, FRotationMatrix::MakeFromXZ(-Up, North).ToQuat());
	if (!Surface->IsVisible()) { Surface->SetVisibility(true); }
}
