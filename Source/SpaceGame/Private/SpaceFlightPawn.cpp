#include "SpaceFlightPawn.h"

#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"

namespace
{
	constexpr double EyeHeightM = 1.75;
	constexpr double MouseRadPerCount = 0.0022;
}

ASpaceFlightPawn::ASpaceFlightPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetFieldOfView(60.f);
	Camera->SetConstraintAspectRatio(false);
	SetRootComponent(Camera);
}

void ASpaceFlightPawn::Place(APlanetActor* InPlanet, const planet::Vec3d& InPositionM, const planet::Vec3d& InHeading)
{
	Planet = InPlanet;
	Position = InPositionM;
	Heading = InHeading;
	PitchRad = 0.0;
}

void ASpaceFlightPawn::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Player = Cast<APlayerController>(GetController());
	if (!Planet || !Player)
	{
		return;
	}
	const planet::TerrainModel& Terrain = Planet->Terrain();

	// "Up" changes as the camera moves round the planet; the heading is kept level against it.
	planet::Vec3d Up = planet::normalized(Position);
	Heading = planet::normalized(Heading - Up * planet::dot(Heading, Up));

	float MouseX = 0.f;
	float MouseY = 0.f;
	Player->GetInputMouseDelta(MouseX, MouseY);
	const double Yaw = static_cast<double>(MouseX) * MouseRadPerCount;
	const planet::Vec3d Right = planet::cross(Heading, Up);
	Heading = planet::normalized(Heading * FMath::Cos(Yaw) + Right * FMath::Sin(Yaw));
	PitchRad = FMath::Clamp(PitchRad + static_cast<double>(MouseY) * MouseRadPerCount, -1.55, 1.55);
	const planet::Vec3d Look = Heading * FMath::Cos(PitchRad) + Up * FMath::Sin(PitchRad);
	const planet::Vec3d Side = planet::cross(Heading, Up);

	if (Player->WasInputKeyJustPressed(EKeys::MouseScrollUp))
	{
		SpeedScale = FMath::Min(SpeedScale * 2.0, 64.0);
	}
	if (Player->WasInputKeyJustPressed(EKeys::MouseScrollDown))
	{
		SpeedScale = FMath::Max(SpeedScale * 0.5, 1.0 / 16.0);
	}

	const auto Held = [Player](const FKey& Key) { return Player->IsInputKeyDown(Key) ? 1.0 : 0.0; };
	planet::Vec3d Move = Look * (Held(EKeys::W) - Held(EKeys::S)) + Side * (Held(EKeys::D) - Held(EKeys::A)) +
		Up * (FMath::Max(Held(EKeys::E), Held(EKeys::SpaceBar)) - Held(EKeys::Q));

	// Walking pace at head height, rising with height above the ground.
	const double GroundM = Terrain.radiusM() + FMath::Max(Terrain.heightAt(Up), 0.0);
	const double AltitudeM = planet::length(Position) - GroundM;
	const double Boost = Player->IsInputKeyDown(EKeys::LeftShift) || Player->IsInputKeyDown(EKeys::RightShift) ? 10.0 : 1.0;
	SpeedMps = FMath::Clamp(4.0 + AltitudeM * 0.6, 4.0, 150000.0) * SpeedScale * Boost;
	if (planet::length(Move) > 0.0)
	{
		Position = Position + planet::normalized(Move) * (SpeedMps * static_cast<double>(DeltaSeconds));
	}
	else
	{
		SpeedMps = 0.0;
	}

	// Never below head height over the ground or the sea.
	Up = planet::normalized(Position);
	const double FloorM = Terrain.radiusM() + FMath::Max(Terrain.heightAt(Up), 0.0) + EyeHeightM;
	if (planet::length(Position) < FloorM)
	{
		Position = Up * FloorM;
	}

	const FRotator Rotation = FRotationMatrix::MakeFromXZ(PlanetUnreal::Direction(Look), PlanetUnreal::Direction(Up)).Rotator();
	SetActorLocationAndRotation(PlanetUnreal::Position(Position), Rotation);

	if (GEngine)
	{
		const double ShownAltitudeM = planet::length(Position) - (FloorM - EyeHeightM);
		GEngine->AddOnScreenDebugMessage(1, 0.f, FColor::White,
			FString::Printf(TEXT("height %.0f m   speed %.0f m/s   %.0f fps   %d patches  %d trees  %d plants"), ShownAltitudeM, SpeedMps,
				DeltaSeconds > 0.f ? 1.f / DeltaSeconds : 0.f, Planet->NumChunks(), Planet->NumTrees(), Planet->NumCover()));
	}
}
