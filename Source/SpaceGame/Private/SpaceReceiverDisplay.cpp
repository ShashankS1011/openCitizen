#include "SpaceReceiver.h"

#include "CanvasTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "RenderingThread.h"
#include "RHIUtilities.h"
#include "SpaceCharacter.h"
#include "SpacePaint.h"
#include "TextureResource.h"

bool ASpaceCharacter::MountReceiver()
{
	if (Scanner && ScannerPage && ScannerDisplay && ScannerGlass) { return true; }
	UStaticMesh* Housing = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Art/Fieldware/SM_field_receiver.SM_field_receiver"));
	UMaterialInterface* Screen = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Ships/Wyvern/M_display.M_display"));
	if (!Screen || !Housing) { return false; }
	// Create only on first use. Hold a single persistent target during a
	// session rather than asking a dock terminal to yield its pool lease.
	ScannerPage = UKismetRenderingLibrary::CreateRenderTarget2D(GetWorld(),800,480,RTF_RGBA8,FLinearColor::Black,false);
	if (!ScannerPage) { return false; }
	ScannerDisplay = UMaterialInstanceDynamic::Create(Screen,this);
	if (!ScannerDisplay) { return false; }
	ScannerDisplay->SetTextureParameterValue(TEXT("Picture"),ScannerPage);
	Scanner = NewObject<UStaticMeshComponent>(this,TEXT("FieldReceiver"));
	Scanner->SetMobility(EComponentMobility::Movable);
	Scanner->SetStaticMesh(Housing);
	Scanner->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Scanner->SetGenerateOverlapEvents(false);
	Scanner->SetCanEverAffectNavigation(false);
	Scanner->SetLightingChannels(true,true,false);
	Scanner->SetVisibility(false);
	Scanner->SetupAttachment(GetRootComponent());
	Scanner->RegisterComponent();

	ScannerGlass = NewObject<UProceduralMeshComponent>(this,TEXT("FieldGlass"));
	ScannerGlass->SetMobility(EComponentMobility::Movable);
	ScannerGlass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ScannerGlass->SetGenerateOverlapEvents(false);
	ScannerGlass->SetCanEverAffectNavigation(false);
	ScannerGlass->SetCastShadow(false);
	ScannerGlass->bAffectDynamicIndirectLighting = false;
	ScannerGlass->bAffectDistanceFieldLighting = false;
	ScannerGlass->SetVisibility(false);
	ScannerGlass->SetupAttachment(Scanner);
	ScannerGlass->RegisterComponent();

	// +X runs across the panel to the operator's right. -Y points to
	// the top of the instrument and +Z points back towards the operator.
	const TArray<FVector> Vertices = {{-8.5,5.1,0.},{8.5,5.1,0.},{8.5,-5.1,0.},{-8.5,-5.1,0.}};
	const TArray<int32> Indices = {0,1,2,0,2,3};
	const TArray<FVector> Normals = {FVector::UpVector,FVector::UpVector,FVector::UpVector,FVector::UpVector};
	const TArray<FVector2D> UV = {{0.,1.},{1.,1.},{1.,0.},{0.,0.}};
	const TArray<FLinearColor> Tint = {FLinearColor::White,FLinearColor::White,FLinearColor::White,FLinearColor::White};
	ScannerGlass->CreateMeshSection_LinearColor(0,Vertices,Indices,Normals,UV,Tint,TArray<FProcMeshTangent>(),false,false);
	ScannerGlass->SetMaterial(0,ScannerDisplay);
	return true;
}

void FSpaceReceiver::Paint(const FSpacePaint& Draw, const SpaceSurvey::FBook& Book) const
{
	using FP = FSpacePaint;
	const FLinearColor Field(.003f,.014f,.018f), Rail(.014f,.083f,.094f), Chalk(.82f,.93f,.88f);
	const FLinearColor Tide(.085f,.76f,.67f), Honey(.99f,.51f,.14f), Dim(.28f,.55f,.55f);
	Draw.Rect(0,0,800,480,Field);
	Draw.Rect(0,0,800,68,Rail);
	// Cutout motif on the shell and an echo of its three steel ribs.
	for (int32 I=0; I<3; ++I) { Draw.Line(30+15*I,48,41+15*I,20,Tide,8); }
	const auto Fit = [&Draw](const FString& Text,float X,float Y,float Width,float Size,FLinearColor Colour, FP::EStyle Style)
	{
		const float Measured = Draw.Measure(Text,Size,Style);
		const float Scale = FMath::Min(1.f,Width/FMath::Max(Measured,1.f));
		Draw.Text(Text,X,Y+.5f*Size*(1.f-Scale),Size*Scale,Colour,FP::Left,Style);
	};
	const FString Due = FString::Printf(TEXT("%d CR DUE"),Book.Due());
	Draw.Text(Due,770,13,33,Book.Due()>0 ? Honey:Dim,FP::Right,FP::Mono);
	Draw.Text(Leaf < 0 ? TEXT("HARRIER   /   FIELD") : TEXT("FIELD NOTES"),98,13,33,Chalk,FP::Left,FP::Bold,48);
	Draw.Rect(23,394,754,3,Rail);
	if (Leaf != INDEX_NONE)
	{
		const auto& Entries = Book.Entries();
		if (Leaf == 0 || !Entries.IsValidIndex(Entries.Num()-Leaf))
		{
			Fit(FString::Printf(TEXT("%d SAMPLES     %d HABITATS"),Book.Count(),Entries.Num()),26,90,741,52,Chalk,FP::Bold);
			Draw.Text(TEXT("A     Log a new habitat"),28,180,38,Tide);
			Draw.Text(TEXT("110 cr"),770,180,38,Tide,FP::Right,FP::Mono);
			Draw.Text(TEXT("B     Recheck 80 m away"),28,241,38,Tide);
			Draw.Text(TEXT("185 cr"),770,241,38,Tide,FP::Right,FP::Mono);
			if (Book.Lead())
			{
				const auto& Goal = Book.Lead().GetValue();
				Fit(Goal.Region()+TEXT("   /   ")+Goal.Habitat(),28,300,739,37,Honey,FP::Bold);
				Fit(Goal.Coordinates(),28,345,739,32,Dim,FP::Mono);
			}
			else { Draw.Text(TEXT("File with a trader or dock master."),28,322,38,Chalk); }
		}
		else
		{
			const auto& Row = Entries[Entries.Num()-Leaf];
			Fit(Row.First.Habitat(),26,81,740,47,Chalk,FP::Bold);
			Draw.Text(Row.First.Region(),30,146,29,Dim,FP::Left,FP::Bold,95);
			Draw.Text(Row.Due() ? TEXT("UNFILED") : TEXT("FILED"),770,146,29,Row.Due() ? Honey:Tide,FP::Right,FP::Bold,95);
			const auto Record = [&Draw,&Fit,&Tide,&Dim](const TCHAR* Label,float Y,const SpaceSurvey::FSite& Sample)
			{
				Draw.Text(Label,32,Y,40,Tide,FP::Left,FP::Bold);
				Fit(Sample.Coordinates(),99,Y,382,40,Tide,FP::Mono);
				Fit(FString::Printf(TEXT("%+.0f M   %+.0f C"),Sample.ElevationM,Sample.TemperatureC),510,Y,262,34,Tide,FP::Mono);
				Fit(FString::Printf(TEXT("DAY %d    %.0f DEG    WIND %.1f M/S"),Sample.Day,Sample.Slope,Sample.WindMps),
					99,Y+45,665,29,Dim,FP::Mono);
			};
			Record(TEXT("A"),198,Row.First);
			if (Row.Second) { Record(TEXT("B"),294,Row.Second.GetValue()); }
			else { Draw.Text(TEXT("B     Recheck 80 m from A"),32,304,37,Dim); }
		}
		Draw.Text(Leaf < Entries.Num() ? TEXT("R    NEXT") : TEXT("R    RETURN"),30,411,35,Tide,FP::Left,FP::Bold);
		Draw.Text(FString::Printf(TEXT("%d / %d"),Leaf+1,Entries.Num()+1),770,411,35,Dim,FP::Right,FP::Mono);
		return;
	}
	const FLinearColor Signal = Lock.bMoved ? Honey:Tide;
	Fit(Target.Title,28,75,745,54,Chalk,FP::Bold);
	Fit(Target.Detail,31,145,745,31,Dim,FP::Mono);
	Draw.Arc(123,283,83,Rail,9);
	const float Sweep = static_cast<float>(FMath::Fmod(Time*109.,360.));
	if (Lock.Fill() > 0.) { Draw.Arc(123,283,83,Signal,9,0.f,360.f*Lock.Fill()); }
	else { Draw.Arc(123,283,83,Signal,6,Sweep,Sweep+39.f); }
	for (int32 I=0; I<16; ++I)
	{
		const float R = I*UE_PI/8.f;
		const FVector2D Axis(FMath::Cos(R),FMath::Sin(R));
		const FVector2D Centre(123,283);
		Draw.Line(Centre+Axis*68.,Centre+Axis*(I%4==0?57.:63.),Dim,2.5f);
	}
	if (!Needle.IsNearlyZero())
	{
		const FVector2D Origin(123,283);
		const FVector2D Across(Needle.Y,-Needle.X);
		Draw.Line(Origin + Needle * 77., Origin + Needle * 98., Honey, 8.);
		Draw.Line(Origin + Needle * 97., Origin + Needle * 82. + Across * 12., Honey, 5.);
		Draw.Line(Origin + Needle * 97., Origin + Needle * 82. - Across * 12., Honey, 5.);
	}
	const FString Level = Lock.Fill() > 0. ? FString::Printf(TEXT("%.0f%%"),Lock.Fill()*100.) :
		!Target.Id ? TEXT("--") : FString::Printf(TEXT("%.1f"),Target.DistanceM);
	Draw.Text(Level,123,258,41,Chalk,FP::Centre,FP::Bold);
	Fit(Target.Top,246,210,523,46,Chalk,FP::Mono);
	Fit(Target.Bottom,246,268,523,45,Chalk,FP::Mono);
	if (!Navigation.IsEmpty()) { Fit(Navigation,248,337,516,33,Honey,FP::Bold); }
	else
	{
		Fit(Target.Id && Target.Kind != EKind::Ground && Notice<=0. ? TEXT("HOLD TO INSPECT") :
			Target.Kind == EKind::Ground ? TEXT("ALT   TEMP   SLOPE   WIND") : TEXT("LINE OF SIGHT"),248,337,516,30,Dim,FP::Mono);
	}
	const FString Status = Notice > 0. ? Message : Lock.bMoved ? FString(TEXT("KEEP STEADY")) : Target.Hint;
	Fit(Status,28,410,558,39,Notice > 0. ? Honey:Signal,FP::Bold);
	Draw.Text(TEXT("R   LOG"),770,414,32,Dim,FP::Right,FP::Mono);
}

void FSpaceReceiver::Draw(UWorld* World,UTextureRenderTarget2D* Page,const SpaceSurvey::FBook& Book) const
{
	UCanvas* Canvas = World->GetCanvasForRenderingToTarget();
	auto* Resource = Page->GameThread_GetRenderTargetResource();
	if (!Canvas || !Resource) { return; }
	World->FlushDeferredParameterCollectionInstanceUpdates();
	ENQUEUE_RENDER_COMMAND(BeginFieldPage)([Resource](FRHICommandListImmediate& Cmd)
	{
		Resource->FlushDeferredResourceUpdate(Cmd);
	});
	FCanvas Batch(Resource,nullptr,World,World->GetFeatureLevel(),FCanvas::CDM_DeferDrawing);
	Canvas->Init(Page->SizeX,Page->SizeY,nullptr,&Batch);
	Paint(FSpacePaint(Canvas,1.f),Book);
	Batch.Flush_GameThread(true);
	Canvas->Canvas = nullptr;
	ENQUEUE_RENDER_COMMAND(EndFieldPage)([Resource](FRHICommandListImmediate& Cmd)
	{
		FRHITexture* TargetTexture = Resource->GetRenderTargetTexture();
		FRHITexture* ViewTexture = Resource->TextureRHI;
		// Match UE 5.8 EndDrawCanvasToRenderTarget. Canvas RDG handles MSAA
		// and may already have returned a shared texture to shader access.
		if (TargetTexture && ViewTexture && !TargetTexture->GetDesc().IsMultisample())
		{
			TransitionAndCopyTexture(Cmd, TargetTexture, ViewTexture, {});
		}
	});
}
