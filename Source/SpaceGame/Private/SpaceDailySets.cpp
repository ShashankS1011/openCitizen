#include "SpaceDailySets.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "SpaceProps.h"

namespace
{
	const FLinearColor Deck(.115f,.12f,.125f), Under_(.03f,.032f,.035f), Orange(.24f,.125f,.03f), Steel(.16f,.17f,.18f), Pale(.33f,.33f,.31f);
	int32 InTheAir = 0;

	struct FBuild
	{
		AActor& Set; USceneComponent* Root; FTransform Foot;
		/** People walk by what they see; only the check for what a thing stands on meets it (the camera's channel). */
		UStaticMeshComponent* Add(const TCHAR* Shape, const FVector& At, const FVector& Size, const FLinearColor& Paint, const float Metal = .3f, const float Rough = .5f, const FRotator& Turn = FRotator::ZeroRotator, const FLinearColor& Glow = FLinearColor::Black) const
		{
			UStaticMeshComponent* Part = SpaceBuild::AddShape(&Set, Root, Shape, Size, FVector::ZeroVector, FRotator::ZeroRotator, Paint, Metal, Rough, Glow);
			Part->SetRelativeLocationAndRotation(Foot.TransformPosition(At), Foot.GetRotation()*Turn.Quaternion());
			Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Part->SetCollisionResponseToAllChannels(ECR_Ignore);
			Part->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
			return Part;
		}
		void Slab(const FVector& At, const FVector& Size, const FLinearColor& Paint, const float Metal = .3f, const float Rough = .5f) const { Add(TEXT("Cube"), At, Size, Paint, Metal, Rough); }
	};
}

/** A low pallet: a deck, a skirt set back beneath it and two dark mouths for the forks. */
void SpaceDailySets::Pallet(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide)
{
	const FBuild B{Set, Root, Foot};
	B.Slab(FVector(0., 0., PalletHigh-2.), FVector(Deep, Wide, 4.), Deck, .55f, .46f);
	B.Slab(FVector(0., 0., 4.5), FVector(Deep-7., Wide-7., 9.), Under_, .1f, .8f);
	for (const double S : {-1., 1.}) { B.Slab(FVector(0., S*(.5*Wide-1.2), PalletHigh-1.8), FVector(Deep+.8, 2.4, 4.2), Orange, .2f, .5f); }
}

void SpaceDailySets::Under(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide, const double High, const uint32 Seed)
{
	if (High < 1.) { return; }
	if (High < 22.)
	{
		FTransform At = Foot;
		At.SetLocation(Foot.TransformPosition(FVector(0., 0., High-PalletHigh)));
		Pallet(Set, Root, At, Deep, Wide);
		return;
	}
	const FBuild B{Set, Root, Foot};
	if (High < 70.)
	{
		// A transit case: a body on two skids, a lid with a seam under it, a rail at each corner, two catches.
		const FLinearColor Shells[] = {FLinearColor(.10f,.13f,.11f), FLinearColor(.16f,.15f,.12f), FLinearColor(.09f,.11f,.15f)}, Shell = Shells[Seed%3];
		const double Lid = FMath::Min(9., High*.24);
		for (const double S : {-1., 1.}) { B.Slab(FVector(0., S*.32*Wide, 1.8), FVector(Deep-3., 6., 3.6), Under_, .1f, .8f); }
		B.Slab(FVector(0., 0., .5*(3.6+High-Lid-1.)), FVector(Deep-1.6, Wide-1.6, High-Lid-4.6), Shell, .25f, .55f);
		B.Slab(FVector(0., 0., High-Lid-.6), FVector(Deep-3., Wide-3., 1.4), Under_, .1f, .8f);
		B.Slab(FVector(0., 0., High-.5*Lid), FVector(Deep, Wide, Lid), Shell*1.18f, .25f, .5f);
		for (const double X : {-1., 1.}) { for (const double Y : {-1., 1.}) { B.Slab(FVector(X*(.5*Deep-1.5), Y*(.5*Wide-1.5), .5*(High-Lid)+1.), FVector(3.6, 3.6, High-Lid-3.), Steel, .75f, .4f); } }
		for (const double X : {-1., 1.}) { for (const double Y : {-1., 1.}) { B.Slab(FVector(X*(.5*Deep+.3), Y*.24*Wide, High-Lid), FVector(1.4, 5., 7.), Steel*1.4f, .8f, .35f); } }
		for (const double Y : {-1., 1.}) { B.Slab(FVector(0., Y*(.5*Wide+.2), .55*High), FVector(16., 1.2, 3.), Under_, .2f, .6f); }
		return;
	}
	// A bench: a thick top with an edge, four legs, rails, and a shelf low down with a box or two on it.
	B.Slab(FVector(0., 0., High-2.), FVector(Deep, Wide, 4.), Pale, .35f, .42f);
	B.Slab(FVector(0., 0., High-5.2), FVector(Deep-5., Wide-5., 2.6), Steel, .7f, .45f);
	for (const double X : {-1., 1.}) { for (const double Y : {-1., 1.}) { B.Slab(FVector(X*(.5*Deep-3.4), Y*(.5*Wide-3.4), .5*(High-5.)), FVector(4., 4., High-5.), Steel, .7f, .45f); } }
	B.Slab(FVector(0., 0., 20.), FVector(Deep-5., Wide-5., 2.2), Deck, .55f, .46f);
	B.Slab(FVector(-1., -.18*Wide, 29.), FVector(.6*Deep, .34*Wide, 16.), FLinearColor(.09f,.11f,.15f), .2f, .55f);
	B.Slab(FVector(1., .22*Wide, 27.), FVector(.5*Deep, .28*Wide, 12.), FLinearColor(.18f,.12f,.06f), .2f, .55f);
}

void SpaceDailySets::Counter(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide, const double High)
{
	const FBuild B{Set, Root, Foot};
	const int32 Fields = FMath::Max(2, FMath::RoundToInt32(Wide/44.));
	B.Slab(FVector(0., 0., High-2.), FVector(Deep, Wide, 4.), FLinearColor(.17f,.105f,.06f), .05f, .34f);
	B.Slab(FVector(0., 0., .5*(High-4.)+4.), FVector(Deep-14., Wide, High-12.), FLinearColor(.075f,.085f,.09f), .3f, .5f);
	B.Slab(FVector(0., 0., 4.), FVector(Deep-24., Wide-2., 8.), Under_, .1f, .8f);
	for (const double X : {-1., 1.}) { for (int32 I = 0; I < Fields; ++I) { B.Slab(FVector(X*(.5*Deep-6.6), ((I+.5)/Fields-.5)*Wide, .52*High), FVector(1.2, Wide/Fields-4., .66*High), FLinearColor(.115f,.125f,.13f), .3f, .46f); } }
	B.Slab(FVector(0., 0., High-5.), FVector(Deep-9., Wide, 2.), FLinearColor(.36f,.25f,.11f), .85f, .3f);
}

void SpaceDailySets::Table(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide, const double High)
{
	const FBuild B{Set, Root, Foot};
	B.Slab(FVector(0., 0., High-1.4), FVector(Deep, Wide, 2.8), FLinearColor(.20f,.13f,.075f), .05f, .36f);
	B.Slab(FVector(0., 0., High-3.6), FVector(Deep-3., Wide-3., 1.8), Steel, .75f, .4f);
	B.Add(TEXT("Cylinder"), FVector(0., 0., .5*(High-4.)), FVector(8., 8., High-4.), Steel, .75f, .4f);
	B.Add(TEXT("Cylinder"), FVector(0., 0., 1.6), FVector(44., 44., 3.2), Deck, .6f, .45f);
}

void SpaceDailySets::Stool(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double High)
{
	const FBuild B{Set, Root, Foot};
	B.Add(TEXT("Cylinder"), FVector(0., 0., High-3.), FVector(40., 40., 6.), FLinearColor(.13f,.07f,.05f), 0.f, .7f);
	B.Add(TEXT("Cylinder"), FVector(0., 0., High-6.8), FVector(35., 35., 1.8), Steel, .8f, .35f);
	B.Add(TEXT("Cylinder"), FVector(0., 0., .5*(High-7.)), FVector(6.5, 6.5, High-7.), Steel, .8f, .35f);
	B.Add(TEXT("Cylinder"), FVector(0., 0., 1.3), FVector(36., 36., 2.6), Deck, .6f, .45f);
}

void SpaceDailySets::Unit(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide, const double High, const uint32 Seed)
{
	const FBuild B{Set, Root, Foot};
	const double X = .5*Deep, Y = .5*Wide, Rim = High-1.6;
	B.Slab(FVector(0., 0., 1.2), FVector(Deep+7., Wide+7., 2.4), Deck, .55f, .46f);
	B.Slab(FVector(0., 0., 2.8), FVector(Deep-2., Wide-2., 1.2), Under_, .1f, .8f);
	for (const double S : {-1., 1.}) { B.Slab(FVector(S*(X-1.), 0., .5*Rim), FVector(2., Wide, Rim), Steel, .7f, .42f); B.Slab(FVector(0., S*(Y-1.), .5*Rim), FVector(Deep-4., 2., Rim), Steel, .7f, .42f); }
	for (const double A : {-1., 1.}) { for (const double C : {-1., 1.}) { B.Add(TEXT("Cylinder"), FVector(A*(X+1.6), C*(Y+1.6), 2.8), FVector(2.2, 2.2, 1.2), Steel*1.4f, .8f, .35f); } }
	// In it: a motor lying across, a block of switches, two pipes, and a small light.
	const bool bOther = (Seed&1u) != 0u;
	const double Side = bOther ? -1. : 1.;
	B.Add(TEXT("Cylinder"), FVector(.18*Deep, Side*.17*Wide, High-4.2), FVector(8., 8., .46*Wide), bOther ? FLinearColor(.10f,.15f,.17f) : FLinearColor(.20f,.15f,.08f), .5f, .42f, FRotator(0., 0., 90.));
	for (const double S : {-.13, .0, .13}) { B.Add(TEXT("Cylinder"), FVector(.18*Deep, (Side*.17+S)*Wide, High-4.2), FVector(8.8, 8.8, 1.2), Steel, .8f, .36f, FRotator(0., 0., 90.)); }
	B.Slab(FVector(-.2*Deep, Side*.12*Wide, High-3.6), FVector(.3*Deep, .5*Wide, 6.), FLinearColor(.06f,.065f,.07f), .3f, .5f);
	for (int32 I = 0; I < 4; ++I) { B.Slab(FVector(-.2*Deep, Side*.12*Wide+(I-1.5)*.1*Wide, High-.4), FVector(4., 1.8, 1.2), Pale, .2f, .5f); }
	for (const double S : {.0, 4.2}) { B.Add(TEXT("Cylinder"), FVector(0., -Side*(.27*Wide+S), High-4.4), FVector(2.8, 2.8, Deep-5.), S > 1. ? FLinearColor(.30f,.13f,.03f) : Steel, .7f, .4f, FRotator(90., 0., 0.)); }
	B.Add(TEXT("Sphere"), FVector(-.34*Deep, -Side*.12*Wide, High-1.4), FVector(1.4, 1.4, 1.4), Steel, .1f, .3f, FRotator::ZeroRotator, bOther ? FLinearColor(1.6f,.5f,.05f) : FLinearColor(.1f,1.2f,.35f));
	// The cover, put down beyond it a little askew, with its handle and two ribs.
	const FRotator Askew(0., bOther ? -9. : 13., 0.);
	const FVector Lid(Deep+9., Side*5., 0.);
	B.Add(TEXT("Cube"), Lid+FVector(0., 0., 1.), FVector(Deep, Wide, 2.), FLinearColor(.21f,.225f,.235f), .45f, .44f, Askew);
	for (const double S : {-.28, .28}) { B.Add(TEXT("Cube"), Lid+Askew.RotateVector(FVector(0., S*Wide, 2.3)), FVector(Deep-6., 2.2, .8), Steel, .7f, .42f, Askew); }
	B.Add(TEXT("Cylinder"), Lid+Askew.RotateVector(FVector(0., 0., 3.4)), FVector(1.4, 1.4, 12.), Under_, .3f, .5f, FRotator(0., 0., 90.)+Askew);
}

void SpaceDailySets::Rail(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Wide, const double High)
{
	const FBuild B{Set, Root, Foot};
	const FRotator Along(0., 0., 90.);
	B.Add(TEXT("Cylinder"), FVector(0., 0., High-2.6), FVector(5.2, 5.2, Wide), Pale, .6f, .35f, Along);
	for (const double Z : {.16, .40, .64}) { B.Add(TEXT("Cylinder"), FVector(0., 0., Z*High), FVector(2.4, 2.4, Wide), Steel, .8f, .35f, Along); }
	for (const double S : {-1., 0., 1.}) { B.Add(TEXT("Cylinder"), FVector(0., S*(.5*Wide-3.), .5*High), FVector(4.4, 4.4, High-3.), Steel, .8f, .35f); B.Slab(FVector(0., S*(.5*Wide-3.), 1.), FVector(12., 12., 2.), Deck, .6f, .45f); }
}

void SpaceDailySets::Panel(AActor& Set, USceneComponent* Root, const FTransform& Foot, const double Deep, const double Wide, const double High, const double OpenHigh)
{
	const FBuild B{Set, Root, Foot};
	const double Face = -.5*Deep, HoleW = 44., HoleH = 34.;
	const FLinearColor Skin(.21f,.225f,.235f), Seam(.03f,.033f,.036f);
	// Round the hatch, not across it.
	const double Low = OpenHigh-.5*HoleH, Top = OpenHigh+.5*HoleH, Side = .5*(Wide-HoleW);
	B.Slab(FVector(1., 0., .5*High), FVector(Deep-2., Wide-1., High-2.), Seam, .2f, .7f);
	const auto Plate = [&](const double Y, const double Z, const double W, const double H, const float Bright) { B.Slab(FVector(Face+.6, Y, Z), FVector(1.6, W-1., H-1.), Skin*Bright, .45f, .44f); };
	Plate(0., .5*(Low-14.)+14., Wide, Low-14., 1.f);
	for (const double S : {-1., 1.}) { Plate(S*.5*(HoleW+Side), OpenHigh, Side, HoleH, .92f); }
	Plate(-.22*Wide, .5*(High+Top), .56*Wide, High-Top, 1.04f);
	Plate(.28*Wide, .5*(High+Top), .44*Wide, High-Top, .86f);
	B.Slab(FVector(Face+1., 0., 7.), FVector(1.4, Wide-1., 13.), Deck, .5f, .5f);
	// What is behind the hatch: pipes, a block of breakers, three small lights.
	for (int32 I = 0; I < 3; ++I) { B.Add(TEXT("Cylinder"), FVector(Face+1.2, -15.+5.*I, OpenHigh), FVector(3., 3., HoleH-3.), I == 1 ? FLinearColor(.30f,.13f,.03f) : Steel, .7f, .4f); }
	B.Slab(FVector(Face+1.2, 9., OpenHigh-2.), FVector(2.4, 20., 20.), FLinearColor(.06f,.065f,.07f), .3f, .5f);
	for (int32 I = 0; I < 4; ++I) { B.Slab(FVector(Face-.2, 2.5+4.4*I, OpenHigh-4.), FVector(1.2, 2.2, 8.), Pale, .2f, .5f); }
	for (int32 I = 0; I < 3; ++I) { B.Add(TEXT("Sphere"), FVector(Face-.1, 3.5+5.*I, OpenHigh+5.), FVector(1.2, 1.2, 1.2), Steel, .1f, .3f, FRotator::ZeroRotator, I == 2 ? FLinearColor(1.6f,.5f,.05f) : FLinearColor(.1f,1.2f,.7f)); }
	// The frame of the hatch, a hinge down one side.
	for (const double S : {-1., 1.}) { B.Slab(FVector(Face, 0., OpenHigh+S*(.5*HoleH+.6)), FVector(2.2, HoleW+3., 1.6), Steel, .8f, .35f); B.Slab(FVector(Face, S*(.5*HoleW+.6), OpenHigh), FVector(2.2, 1.6, HoleH+3.), Steel, .8f, .35f); }
}

double SpaceDailySets::Gap(const UWorld& World, const FVector& At, const FVector& Up, const AActor* Not)
{
	constexpr double Over = 5., Deep = 60.;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyGap), true, Not);
	double Least = Deep;
	FHitResult Hit;
	// (A little way round as well: a grating or the edge of a tray is ground enough.)
	const FVector Side = FVector::CrossProduct(Up, FMath::Abs(Up.X) < .9 ? FVector::ForwardVector : FVector::RightVector).GetSafeNormal(), Other = Up^Side;
	for (const FVector& Off : {FVector::ZeroVector, Side*4., -Side*4., Other*4., -Other*4.})
	{
		for (const ECollisionChannel Channel : {ECC_Visibility, ECC_Camera})
		{
			if (World.LineTraceSingleByChannel(Hit, At+Off+Up*Over, At+Off-Up*Deep, Channel, Query)) { Least = FMath::Min(Least, FMath::Abs(Hit.Distance-Over)); }
		}
	}
	return Least;
}

int32 SpaceDailySets::Aloft(const bool bReset) { const int32 Was = InTheAir; if (bReset) { InTheAir = 0; } return Was; }

void SpaceDailySets::Check(const UWorld& World, const FVector& At, const FVector& Up, const AActor* Not, const FString& What)
{
	const double Air = Gap(World, At, Up, Not);
	if (Air <= 3.) { return; }
	++InTheAir;
	UE_LOG(LogTemp, Warning, TEXT("[aloft] %s is left with %.0f cm of air under it%s"), *What, Air, Air >= 60. ? TEXT(" or more") : TEXT(""));
}
