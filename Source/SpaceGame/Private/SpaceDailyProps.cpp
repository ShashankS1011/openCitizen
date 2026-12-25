#include "SpaceDailyProps.h"

#include "Components/PointLightComponent.h"
#include "SpaceEffects.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "SpaceMetaHuman.h"

namespace
{
	using SpaceDaily::EItem;

	struct FPaint { FLinearColor Color; float Metal = 0.f, Rough = .6f; FLinearColor Glow = FLinearColor::Black; };
	const FPaint Steel{{.42f,.43f,.45f}, .9f, .34f}, Dark{{.030f,.033f,.038f}, .2f, .48f}, Rubber{{.018f,.018f,.020f}, 0.f, .82f},
		China{{.66f,.64f,.59f}, 0.f, .30f}, Wood{{.23f,.13f,.065f}, 0.f, .62f}, Paper{{.62f,.57f,.47f}, 0.f, .92f}, Crust{{.50f,.27f,.10f}, 0.f, .80f},
		Green{{.10f,.24f,.05f}, 0.f, .70f}, Broth{{.42f,.22f,.07f}, 0.f, .32f}, Amber{{.9f,.42f,.08f}, 0.f, .5f, {.9f,.34f,.05f}}, Teal{{.05f,.32f,.34f}, 0.f, .5f, {.02f,.34f,.38f}};

	/** Pieces are added one by one; what is painted alike is drawn together. */
	struct FBuild
	{
		struct FPart { FPaint Paint; TArray<FVector> V, N; TArray<FVector2D> UV; TArray<int32> T; };
		TArray<FPart> Parts;

		FPart& Of(const FPaint& Paint)
		{
			for (FPart& Part : Parts) { if (Part.Paint.Color == Paint.Color && Part.Paint.Rough == Paint.Rough) { return Part; } }
			Parts.AddDefaulted();
			Parts.Last().Paint = Paint;
			return Parts.Last();
		}

		static void Face(FPart& P, const FVector& A, const FVector& B, const FVector& C, const FVector& Out)
		{
			// (The engine draws the side its vertices run clockwise on.)
			const bool bTurn = FVector::DotProduct(FVector::CrossProduct(B-A, C-A), Out) > 0.;
			const int32 At = P.V.Num();
			P.V.Append({A, bTurn ? C : B, bTurn ? B : C});
			for (int32 I = 0; I < 3; ++I) { P.N.Add(Out); P.UV.Add(FVector2D::ZeroVector); P.T.Add(At+I); }
		}

		/** A shape turned on a lathe: (radius, height) from one end of the middle to the other. */
		void Lathe(const FPaint& Paint, const TArray<FVector2D>& Line, const FTransform& At = FTransform::Identity, const int32 Sides = 20)
		{
			FPart& P = Of(Paint);
			for (int32 K = 0; K+1 < Line.Num(); ++K)
			{
				const FVector2D Way = (Line[K+1]-Line[K]).GetSafeNormal();
				const int32 First = P.V.Num();
				for (int32 S = 0; S <= Sides; ++S)
				{
					const double A = UE_DOUBLE_TWO_PI*S/Sides;
					const FVector Out = At.TransformVectorNoScale(FVector(Way.Y*FMath::Cos(A), Way.Y*FMath::Sin(A), -Way.X));
					for (const FVector2D& Q : {Line[K], Line[K+1]})
					{
						P.V.Add(At.TransformPosition(FVector(Q.X*FMath::Cos(A), Q.X*FMath::Sin(A), Q.Y)));
						P.N.Add(Out); P.UV.Add(FVector2D(static_cast<double>(S)/Sides, Q.Y*.05));
					}
				}
				for (int32 S = 0; S < Sides; ++S)
				{
					const int32 I = First+2*S;
					P.T.Append({I, I+2, I+1, I+1, I+2, I+3});
				}
			}
		}

		/** A box with its edges taken off. */
		void Box(const FPaint& Paint, const FVector& Min, const FVector& Max, const double Edge = .4, const FTransform& At = FTransform::Identity)
		{
			FPart& P = Of(Paint);
			const FVector C = .5*(Min+Max), H = .5*(Max-Min);
			const double E = FMath::Min3(Edge, .45*H.GetMin(), 4.);
			const auto Point = [&](const int32 Axis, const FVector& Sign)
			{
				FVector Q = H-FVector(E);
				Q[Axis] = H[Axis];
				return At.TransformPosition(C+Q*Sign);
			};
			const auto Way = [&At](const FVector& V) { return At.TransformVectorNoScale(V.GetSafeNormal()); };
			for (int32 Axis = 0; Axis < 3; ++Axis)
			{
				const int32 U = (Axis+1)%3, W = (Axis+2)%3;
				for (const double S : {-1., 1.})
				{
					FVector Q[4];
					for (int32 K = 0; K < 4; ++K) { FVector Sign; Sign[Axis] = S; Sign[U] = K == 0 || K == 3 ? -1. : 1.; Sign[W] = K < 2 ? -1. : 1.; Q[K] = Point(Axis, Sign); }
					FVector Out = FVector::ZeroVector; Out[Axis] = S;
					Face(P, Q[0], Q[1], Q[2], Way(Out)); Face(P, Q[0], Q[2], Q[3], Way(Out));
				}
				// The edges that run along this axis.
				for (const double A : {-1., 1.}) { for (const double B : {-1., 1.})
				{
					FVector Low, High; Low[Axis] = -1.; High[Axis] = 1.; Low[U] = High[U] = A; Low[W] = High[W] = B;
					FVector Out = FVector::ZeroVector; Out[U] = A; Out[W] = B;
					Face(P, Point(U, Low), Point(U, High), Point(W, High), Way(Out)); Face(P, Point(U, Low), Point(W, High), Point(W, Low), Way(Out));
				} }
			}
			for (const double X : {-1., 1.}) { for (const double Y : {-1., 1.}) { for (const double Z : {-1., 1.})
			{
				const FVector Sign(X, Y, Z);
				Face(P, Point(0, Sign), Point(1, Sign), Point(2, Sign), Way(Sign));
			} } }
		}

		void Rod(const FPaint& Paint, const FVector& A, const FVector& B, const double R0, const double R1, const int32 Sides = 12)
		{
			const double Long = FVector::Dist(A, B), Round = FMath::Min3(.35*R0, .35*R1, .4*Long);
			Lathe(Paint, {{0.,0.}, {R0-Round,0.}, {R0,Round}, {R1,Long-Round}, {R1-Round,Long}, {0.,Long}}, FTransform(FRotationMatrix::MakeFromZ(B-A).ToQuat(), A), Sides);
		}

		UProceduralMeshComponent* Finish(AActor& Owner, USceneComponent* Parent) const
		{
			UProceduralMeshComponent* Mesh = NewObject<UProceduralMeshComponent>(&Owner);
			Mesh->SetMobility(EComponentMobility::Movable);
			Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Mesh->SetCanEverAffectNavigation(false);
			Mesh->bUseAsyncCooking = false;
			Mesh->SetupAttachment(Parent);
			Mesh->RegisterComponent();
			UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_Prop.M_Prop"));
			for (int32 I = 0; I < Parts.Num(); ++I)
			{
				const FPart& P = Parts[I];
				Mesh->CreateMeshSection_LinearColor(I, P.V, P.T, P.N, P.UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
				if (!Base) { continue; }
				UMaterialInstanceDynamic* Surface = UMaterialInstanceDynamic::Create(Base, Mesh);
				Surface->SetVectorParameterValue(TEXT("Color"), P.Paint.Color);
				// (Given as a share of a lit screen; the world wants nits. As they were, no lamp or screen of theirs ever gave any light.)
				static const bool bPriorArc = FParse::Param(FCommandLine::Get(), TEXT("PriorArc"));
				Surface->SetVectorParameterValue(TEXT("Glow"), P.Paint.Glow*(bPriorArc ? 1.f : 600.f));
				Surface->SetScalarParameterValue(TEXT("Metallic"), P.Paint.Metal);
				Surface->SetScalarParameterValue(TEXT("Roughness"), P.Paint.Rough);
				Mesh->SetMaterial(I, Surface);
			}
			return Mesh;
		}
	};

	FPaint Shade(FPaint Paint, const uint32 Seed, const double Much = .22)
	{
		Paint.Color *= static_cast<float>(1.+Much*((Seed%17)/8.-1.));
		return Paint;
	}

	bool Shape(const EItem Item, FBuild& B, const uint32 Seed)
	{
		static const FPaint Glazes[] = {{{.07f,.20f,.24f},0.f,.26f}, {{.56f,.50f,.41f},0.f,.34f}, {{.30f,.10f,.06f},0.f,.30f}, {{.10f,.11f,.13f},0.f,.36f}};
		const FPaint& Glaze = Glazes[Seed%4];
		switch (Item)
		{
		case EItem::Plate:
			B.Lathe(China, {{0.,0.}, {6.2,0.}, {6.6,.4}, {11.,2.}, {11.,2.35}, {6.6,.95}, {0.,.8}}, FTransform::Identity, 28);
			B.Lathe(Crust, {{4.2,.8}, {4.,2.2}, {2.6,3.1}, {0.,3.4}}, FTransform(FQuat::Identity, FVector(1.6,-1.2,0.), FVector(1.,.72,1.)), 14);
			B.Lathe(Green, {{2.8,.8}, {2.3,2.1}, {0.,2.7}}, FTransform(FVector(-3.3,1.9,0.)), 9);
			B.Lathe(Shade(Amber, 3, .0), {{1.6,.8}, {1.4,1.8}, {0.,2.1}}, FTransform(FVector(1.2,3.9,0.)), 10);
			return true;
		case EItem::Tray:
			// (Of a warm brown: the dark one lay on a counter like a hole in it.)
			B.Lathe(FPaint{{.155f,.082f,.040f}, 0.f, .40f}, {{0.,0.}, {17.6,0.}, {18.6,.6}, {19.,1.9}, {18.6,2.}, {18.,.9}, {0.,.7}}, FTransform::Identity, 36);
			B.Lathe(FPaint{{.23f,.135f,.070f}, 0.f, .46f}, {{15.2,.72}, {15.4,.78}, {14.4,.78}, {14.2,.70}}, FTransform::Identity, 36);
			B.Lathe(Steel, {{18.95,1.75}, {19.1,2.0}, {18.8,2.1}}, FTransform::Identity, 36);
			return true;
		case EItem::Bottle:
		{
			static const FPaint Glass[] = {{{.02f,.075f,.05f},0.f,.10f}, {{.10f,.035f,.008f},0.f,.12f}, {{.02f,.05f,.10f},0.f,.10f}};
			B.Lathe(Glass[Seed%3], {{0.,0.}, {3.3,0.}, {3.7,.5}, {3.7,16.}, {3.2,18.6}, {1.55,21.4}, {1.35,27.}, {1.6,27.3}, {1.6,28.6}, {1.2,29.}, {.9,28.4}}, FTransform::Identity, 24);
			B.Lathe(Shade(Paper, Seed), {{3.74,5.}, {3.76,5.1}, {3.76,13.4}, {3.74,13.5}}, FTransform::Identity, 24);
			B.Lathe(Teal, {{3.78,6.1}, {3.79,6.9}}, FTransform::Identity, 24);
			return true;
		}
		case EItem::Flask:
			B.Lathe(Shade({{.16f,.18f,.19f}, .75f, .42f}, Seed, .6), {{0.,0.}, {3.,0.}, {3.4,.5}, {3.4,15.}, {2.9,17.}, {2.,18.}}, FTransform::Identity, 22);
			B.Lathe(Seed&1 ? Rubber : Glaze, {{3.44,3.}, {3.5,3.1}, {3.5,9.4}, {3.44,9.5}}, FTransform::Identity, 22);
			B.Lathe(Steel, {{2.,18.}, {1.9,18.2}, {1.9,20.8}, {1.5,21.}, {1.3,20.4}}, FTransform::Identity, 18);
			return true;
		case EItem::Broom:
			B.Rod(Shade(Steel, Seed), {0.,0.,9.}, {0.,0.,128.}, 1.15, 1.15);
			B.Rod(Rubber, {0.,0.,108.}, {0.,0.,141.}, 1.45, 1.45);
			B.Box(Dark, {-15.5,-2.6,6.}, {15.5,2.6,10.}, .8);
			for (int32 I = 0; I < 15; ++I)
			{
				const double X = -14.3+28.6*I/14.;
				B.Box(Shade({{.16f,.14f,.10f}, 0.f, .9f}, I*5+3, .3), {X-.9,-2.2,0.}, {X+.9,2.2,6.2}, .2, FTransform(FRotator(0.,0.,(I%3-1)*2.5)));
			}
			return true;
		case EItem::Torch:
			B.Rod(Rubber, {0.,0.,-8.}, {0.,0.,6.}, 1.75, 1.6);
			B.Rod(Steel, {0.,0.,-9.6}, {0.,0.,-8.}, 1.2, 1.5);
			B.Box(Shade(Amber, 0, 0.), {-2.6,-1.7,5.4}, {5.,1.7,9.4}, .7);
			B.Rod(Dark, {3.,0.,7.2}, {12.5,0.,4.6}, 1.15, .85);
			B.Rod(Steel, {12.3,0.,4.65}, {20.6,0.,3.05}, .62, .30);
			B.Box(Steel, {1.5,-.35,1.5}, {2.4,.35,5.6}, .15);
			return true;
		case EItem::Toolbox:
			B.Box(Seed&1 ? FPaint{{.36f,.10f,.03f}, .3f, .46f} : FPaint{{.05f,.13f,.17f}, .3f, .46f}, {-20.,-9.5,0.}, {20.,9.5,13.4}, 1.);
			B.Box(Dark, {-20.3,-9.8,12.9}, {20.3,9.8,14.}, .4);
			B.Box(Shade(Steel, Seed), {-19.6,-9.2,14.}, {19.6,9.2,17.6}, 1.2);
			for (const double X : {-11., 11.}) { B.Box(Steel, {X-1.6,9.3,11.}, {X+1.6,10.5,15.4}, .3); B.Rod(Steel, {X*.72,0.,17.}, {X*.72,0.,22.6}, .7, .7); }
			B.Rod(Rubber, {-9.2,0.,22.5}, {9.2,0.,22.5}, 1.35, 1.35);
			return true;
		case EItem::Bag:
		{
			static const FPaint Cloths[] = {{{.27f,.19f,.11f},0.f,.9f}, {{.06f,.09f,.11f},0.f,.86f}, {{.22f,.06f,.05f},0.f,.88f}, {{.34f,.32f,.27f},0.f,.92f}};
			const FPaint& Stuff = Cloths[Seed%4];
			B.Box(Stuff, {-13.5,-5.4,0.}, {13.5,5.4,19.}, 2.6);
			B.Box(Stuff, {-14.2,-3.6,15.}, {14.2,3.6,23.}, 1.6);
			for (const double Y : {-2.2, 2.2})
			{
				B.Rod(Rubber, {-7.,Y,22.}, {-3.2,Y*.4,33.4}, .55, .5); B.Rod(Rubber, {7.,Y,22.}, {3.2,Y*.4,33.4}, .55, .5);
				B.Rod(Rubber, {-3.4,Y*.4,33.7}, {3.4,Y*.4,33.7}, .6, .6);
			}
			if (Seed&4) { B.Lathe(Crust, {{1.9,0.}, {2.1,8.}, {1.4,11.}, {0.,11.6}}, FTransform(FRotator(14.,0.,8.), FVector(-5.,0.,19.5)), 12); B.Lathe(Green, {{1.,0.}, {3.4,4.}, {2.,8.}, {0.,9.}}, FTransform(FRotator(-8.,0.,0.), FVector(5.,0.,20.)), 9); }
			return true;
		}
		case EItem::Sticks:
			B.Rod(Wood, {-.45,.25,-11.}, {-.18,.05,12.}, .36, .17, 8);
			B.Rod(Wood, {.55,-.25,-11.}, {.2,-.05,12.}, .36, .17, 8);
			return true;
		case EItem::Fork:
			B.Box(Steel, {-.55,-.14,-9.}, {.55,.14,4.6}, .12);
			B.Box(Steel, {-1.15,-.12,4.4}, {1.15,.16,6.8}, .10);
			for (int32 I = 0; I < 4; ++I) { const double X = -.9+.6*I; B.Box(Steel, {X-.16,-.1,6.6}, {X+.16,.12,11.}, .06); }
			return true;
		case EItem::Roll:
		{
			const FTransform Along(FRotationMatrix::MakeFromZ(FVector::ForwardVector).ToQuat());
			B.Lathe(Crust, {{0.,-6.8}, {1.9,-6.4}, {2.5,-4.}, {2.5,3.8}, {2.1,5.8}, {1.2,6.5}}, Along, 16);
			B.Lathe(Green, {{1.2,6.5}, {.8,6.7}, {0.,6.3}}, Along, 10);
			B.Lathe(Shade(Paper, Seed), {{0.,-7.4}, {2.1,-7.1}, {2.75,-4.2}, {2.8,.9}, {2.6,1.3}}, Along, 11);
			return true;
		}
		case EItem::Stylus:
			B.Rod(Dark, {0.,0.,-7.}, {0.,0.,5.4}, .46, .46, 10);
			B.Rod(Teal, {0.,0.,5.2}, {0.,0.,7.}, .34, .10, 10);
			return true;
		case EItem::Driver:
			B.Rod(Seed&1 ? FPaint{{.46f,.14f,.02f}, 0.f, .5f} : Rubber, {0.,0.,-6.}, {0.,0.,4.2}, 1.55, 1.75);
			B.Rod(Teal, {0.,0.,4.}, {0.,0.,4.9}, 1.3, 1.3);
			B.Rod(Steel, {0.,0.,4.8}, {0.,0.,15.}, .42, .30, 10);
			return true;
		case EItem::Lamp:
			B.Rod(Dark, {0.,0.,-8.}, {0.,0.,5.6}, 1.5, 1.6);
			B.Rod(Steel, {0.,0.,5.4}, {0.,0.,8.6}, 1.8, 2.1);
			B.Rod({{.9f,.92f,1.f}, 0.f, .3f, {3.f,3.1f,3.4f}}, {0.,0.,8.3}, {0.,0.,9.}, 1.75, 1.75);
			return true;
		case EItem::Grinder:
		{
			const FTransform Along(FRotationMatrix::MakeFromZ(FVector::ForwardVector).ToQuat());
			B.Lathe(Rubber, {{0.,-11.}, {2.1,-10.6}, {2.5,-9.}, {2.3,-1.}, {2.8,3.}, {2.8,8.}}, Along, 18);
			B.Lathe(Shade({{.05f,.24f,.27f}, .1f, .45f}, Seed, .3), {{2.85,-1.}, {3.05,0.}, {3.05,6.}, {2.6,8.2}, {0.,8.6}}, Along, 18);
			B.Box(Steel, {7.6,-2.6,-2.4}, {17.4,2.6,2.6}, 1.1);
			B.Rod(Steel, {15.,0.,2.4}, {15.,0.,4.4}, 1.1, 1.1);
			B.Lathe(Dark, {{0.,4.1}, {6.1,4.1}, {6.3,4.35}, {6.1,4.7}, {1.6,4.7}, {1.4,5.1}, {0.,5.1}}, FTransform(FVector(15.,0.,0.)), 28);
			B.Box(Dark, {8.4,-6.6,2.3}, {15.,6.6,3.3}, .5);
			B.Rod(Rubber, {13.,-2.4,0.}, {13.,-12.5,-1.}, 1.4, 1.5);
			return true;
		}
		case EItem::Shield:
			B.Rod(Rubber, {0.,0.,-6.5}, {0.,0.,6.}, 1.5, 1.6);
			B.Box(Shade({{.055f,.062f,.070f}, .1f, .55f}, Seed, .3), {4.4,-11.5,5.}, {5.6,11.5,33.}, 1.2);
			B.Box(Dark, {.6,-1.3,4.6}, {5.,1.3,7.4}, .5);
			B.Box(Steel, {5.5,-6.6,18.4}, {6.3,6.6,26.6}, .5);
			B.Box({{.012f,.030f,.022f}, .2f, .06f}, {6.2,-5.6,19.4}, {6.5,5.6,25.6}, .1);
			B.Box({{.012f,.030f,.022f}, .2f, .06f}, {4.1,-5.6,19.4}, {4.45,5.6,25.6}, .1);
			return true;
		case EItem::Roller:
		{
			static const FPaint Coats[] = {{{.52f,.50f,.45f},0.f,.4f}, {{.05f,.20f,.24f},0.f,.4f}, {{.42f,.13f,.04f},0.f,.4f}, {{.10f,.12f,.14f},0.f,.4f}};
			B.Rod(Rubber, {0.,0.,-7.}, {0.,0.,5.5}, 1.5, 1.35);
			B.Rod(Steel, {0.,0.,5.}, {0.,0.,14.}, .34, .34, 8); B.Rod(Steel, {0.,0.,13.8}, {0.,-10.6,17.}, .34, .34, 8);
			B.Rod(Steel, {0.,-10.6,16.8}, {0.,-10.6,25.}, .34, .34, 8); B.Rod(Steel, {0.,-10.8,25.}, {0.,-8.6,25.}, .34, .34, 8);
			B.Rod(Coats[Seed%4], {0.,-9.,25.}, {0.,9.,25.}, 3.3, 3.3, 18);
			return true;
		}
		case EItem::Mop:
			B.Rod(Shade(Steel, Seed), {0.,0.,5.}, {0.,0.,128.}, 1.15, 1.15);
			B.Rod(Rubber, {0.,0.,108.}, {0.,0.,141.}, 1.45, 1.45);
			B.Box(Dark, {-13.,-4.4,3.}, {13.,4.4,5.4}, .8);
			for (int32 I = 0; I < 11; ++I) { const double X = -13.+26.*I/10.; B.Box(Shade({{.36f,.37f,.36f}, 0.f, .95f}, I*7+2, .2), {X-1.4,-6.6,0.}, {X+1.4,6.6,3.2}, .9, FTransform(FRotator(0.,(I%3-1)*5.,0.))); }
			return true;
		case EItem::Hose:
		{
			// Six turns, none quite on the last, and an end that hangs.
			const FPaint Skin = Shade(Seed&1 ? FPaint{{.34f,.13f,.02f}, 0.f, .62f} : FPaint{{.025f,.030f,.034f}, 0.f, .6f}, Seed, .3);
			for (int32 I = 0; I < 6; ++I)
			{
				const double Wide = 14.6+.8*((I*7+static_cast<int32>(Seed))%4), Y = 2.9*(I-2.5);
				TArray<FVector2D> Ring;
				for (int32 K = 0; K <= 8; ++K) { const double A = UE_DOUBLE_TWO_PI*K/8; Ring.Add({Wide+1.35*FMath::Cos(A), 1.35*FMath::Sin(A)}); }
				B.Lathe(Skin, Ring, FTransform(FRotationMatrix::MakeFromZ(FVector(1.,.05*(I%3-1),.04*(I%2))).ToQuat(), FVector(Y*.55,.6*(I%3-1),-.5*(I%2))), 30);
			}
			B.Rod(Skin, {4.,13.6,-3.}, {5.4,12.4,-24.}, 1.3, 1.3); B.Rod(Steel, {5.4,12.4,-23.6}, {5.7,12.1,-29.}, 1.75, 1.9);
			return true;
		}
		case EItem::Pan:
			B.Lathe(Dark, {{0.,0.}, {10.6,0.}, {11.4,.5}, {13.4,4.2}, {13.1,4.3}, {11.,.95}, {0.,.7}}, FTransform::Identity, 30);
			B.Rod(Steel, {-12.4,0.,3.4}, {-17.,0.,4.6}, .8, .9); B.Rod(Rubber, {-16.5,0.,4.5}, {-33.,0.,5.4}, 1.15, 1.4);
			for (int32 I = 0; I < 9; ++I)
			{
				const double A = I*2.4+Seed, Far = 2.2+.85*I;
				B.Lathe(I%3 == 0 ? Green : I%3 == 1 ? Crust : Shade(Amber, 0, 0.), {{1.5,.7}, {1.3,1.6}, {0.,2.}}, FTransform(FRotator(0.,A*57.3,0.), FVector(Far*FMath::Cos(A), Far*FMath::Sin(A), 0.), FVector(1.3,.8,1.)), 8);
			}
			return true;
		case EItem::Spatula:
			B.Rod(Wood, {0.,0.,-6.5}, {0.,0.,6.}, 1.1, .95); B.Box(Steel, {-.55,-.16,5.6}, {.55,.16,17.6}, .12);
			B.Box(Steel, {-3.3,-.14,17.}, {3.3,.14,25.4}, .12);
			return true;
		case EItem::Knife:
			B.Box(Rubber, {-1.3,-.9,-7.}, {1.3,.9,5.2}, .6); B.Box(Steel, {-1.4,-.5,5.}, {1.6,.5,6.2}, .3);
			B.Box(Shade(Steel, 9), {-1.2,-.13,6.}, {2.9,.13,22.}, .1); B.Box(Shade(Steel, 9), {-1.2,-.11,21.8}, {1.7,.11,25.6}, .1);
			return true;
		case EItem::Slab:
			B.Box(Shade(Wood, Seed), {-13.,-19.,0.}, {13.,19.,2.}, .7);
			for (int32 I = 0; I < 13; ++I)
			{
				const double Y = -15.+1.15*I, X = 2.6*FMath::Sin(I*2.1+Seed);
				B.Lathe(I%2 ? Green : Shade(Green, 14, .5), {{0.,1.9}, {1.9,2.}, {2.,2.4}, {0.,2.6}}, FTransform(FRotator(0.,0.,12.*(I%3-1)), FVector(X, Y, .1)), 10);
			}
			B.Lathe(Shade(Crust, 15), {{0.,-6.}, {1.9,-5.}, {2.3,0.}, {1.7,5.}, {0.,6.4}}, FTransform(FRotationMatrix::MakeFromZ(FVector(0.,1.,0.)).ToQuat(), FVector(1.,9.,4.2)), 12);
			return true;
		case EItem::Hob:
			B.Box(Dark, {-15.,-16.,0.}, {15.,16.,4.6}, 1.); B.Box(Steel, {-15.3,-16.3,.8}, {15.3,16.3,1.8}, .4);
			B.Lathe({{.30f,.05f,.01f}, 0.f, .5f, {1.5f,.22f,.03f}}, {{8.6,4.62}, {11.2,4.75}, {11.3,4.6}}, FTransform::Identity, 30);
			return true;
		case EItem::Pack:
		{
			static const FPaint Boxes[] = {{{.44f,.40f,.31f},0.f,.8f}, {{.06f,.22f,.24f},0.f,.6f}, {{.40f,.15f,.05f},0.f,.65f}, {{.12f,.13f,.16f},0.f,.6f}};
			B.Box(Boxes[Seed%4], {-4.6,-6.,0.}, {4.6,6.,14.}, .35);
			B.Box(Shade(Paper, Seed), {-4.7,-4.6,3.4}, {4.7,4.6,9.4}, .05); B.Box(Teal, {-4.75,-4.6,10.2}, {4.75,4.6,10.9}, .05);
			return true;
		}
		case EItem::Takeout:
			B.Lathe(Shade(Paper, Seed, .15), {{0.,0.}, {4.4,0.}, {5.6,9.6}, {5.4,9.7}, {5.1,7.6}}, FTransform(FRotator(0.,45.,0.)), 4);
			B.Lathe(Crust, {{4.9,7.8}, {3.,8.7}, {0.,9.}}, FTransform::Identity, 12);
			for (int32 I = 0; I < 5; ++I) { B.Rod(Shade(Amber, 0, 0.), {-3.+I*1.5,-2.6+(I%2)*2.,8.3}, {-1.6+I*1.1,2.4-(I%3),9.1}, .3, .3, 6); }
			return true;
		default: return false;
		}
	}

	FName Model(const EItem Item)
	{
		switch (Item)
		{
		case EItem::Coffee: return TEXT("prop_coffee_cup");
		case EItem::Tea: return TEXT("prop_tea_cup");
		case EItem::Mug: return TEXT("prop_tin_mug");
		case EItem::Glass: return TEXT("prop_cocktail_glass");
		case EItem::Bowl: return TEXT("prop_noodle_bowl");
		case EItem::Cloth: return TEXT("prop_serving_cloth");
		case EItem::Pad: return TEXT("prop_datapad");
		case EItem::Board: return TEXT("prop_clipboard");
		case EItem::Wrench: return TEXT("prop_wrench_tool");
		case EItem::Scanner: return TEXT("prop_scanner");
		case EItem::Crate: return TEXT("prop_cargo_crate_small");
		default: return NAME_None;
		}
	}
}

namespace
{
	using SpaceCarry::ELoad;

	/** A filled sack, its ends drawn together, creased, and bent over whatever carries it. */
	void SackSkin(const double Bent, const uint32 Seed, TArray<FVector>& V, TArray<FVector>& N, TArray<FVector2D>& UV, TArray<int32>& T)
	{
		const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(ELoad::Sack);
		// (Its mouth: drawn together, tied, and what is left of the cloth standing out beyond the string.)
		constexpr struct { double Off, Thick; } Mouth[] = {{1.6,.17}, {4.,.27}, {7.,.38}, {9.5,.44}, {9.8,.02}};
		constexpr int32 Long = 48, Round = 24, All = Long+UE_ARRAY_COUNT(Mouth);
		const double Phase = Seed%97;
		for (int32 I = 0; I <= All; ++I)
		{
			const double S = FMath::Min(1., 2.*I/Long-1.), Full = FMath::Pow(FMath::Max(0., 1.-FMath::Pow(FMath::Abs(S), 5.)), .42), Thick = I > Long ? Mouth[I-Long-1].Thick : 0.;
			const double Neck = I == 0 ? .01 : I > Long ? Thick*.8 : FMath::Lerp(.16, 1., Full);
			// (What is in it runs down to both ends, and leaves it thin over the shoulder.)
			const double Top = FMath::Exp(-FMath::Square(S/.34)), Slump = 1.+Bent*(-.40*Top+.16*FMath::Exp(-FMath::Square((FMath::Abs(S)-.68)/.24)));
			double Along, Up, Turn;
			SpaceCarry::Drape(S*.5*Load.Wide+(I > Long ? Mouth[I-Long-1].Off : 0.), Bent, Along, Up, Turn);
			for (int32 K = 0; K <= Round; ++K)
			{
				const double A = UE_DOUBLE_TWO_PI*K/Round, C = FMath::Cos(A), Z = FMath::Sin(A);
				// (Rather flat beneath, where it lies.)
				const double Crease = 1.-FMath::Abs(FMath::Sin(2.5*A+3.5*S+Phase)), Fold = 1.-.13*Crease*Crease*Crease*(1.-.55*Full)-.05*FMath::Pow(1.-FMath::Abs(FMath::Sin(7.*S+1.5*A+Phase)), 4.)+(I > Long ? .20*FMath::Sin(6.*A+Phase) : 0.)+.026*FMath::Sin(11.*S+3.*A+Phase*.7)+.05*Bent*FMath::Exp(-FMath::Square((FMath::Abs(S)-.38)/.16))*FMath::Sin(46.*FMath::Abs(S)+2.*FMath::Sin(A)+Phase)*(1.-.6*Z);
				const double Out = FMath::Sign(C)*FMath::Pow(FMath::Abs(C), .72)*.5*Load.Deep*Neck*Fold;
				const double High = .5*Load.High+FMath::Sign(Z)*FMath::Pow(FMath::Abs(Z), Z < 0. ? .55 : .85)*.5*Load.High*(I == 0 ? .01 : I > Long ? Thick*1.3 : FMath::Lerp(.24, 1., Full))*Fold;
				V.Add(FVector(Out*(1.+.10*Bent*Top), Along+FMath::Sin(Turn)*High*Slump, Up+FMath::Cos(Turn)*High*Slump));
				UV.Add(FVector2D(S*2., static_cast<double>(K)/Round));
			}
		}
		N.Init(FVector::ZeroVector, V.Num());
		for (int32 I = 0; I < All; ++I) for (int32 K = 0; K < Round; ++K)
		{
			const int32 A = I*(Round+1)+K, B = A+1, C = A+Round+1, D = C+1;
			for (const auto& F : {FIntVector(A, B, C), FIntVector(B, D, C)})
			{
				const FVector Way = FVector::CrossProduct(V[F.Y]-V[F.X], V[F.Z]-V[F.X]);
				const FVector Middle = (V[F.X]+V[F.Y]+V[F.Z])/3.;
				double Along, Up, Turn;
				SpaceCarry::Drape((2.*(I+.5)/Long-1.)*.5*Load.Wide, Bent, Along, Up, Turn);
				const FVector Heart(0., Along+FMath::Sin(Turn)*.5*Load.High, Up+FMath::Cos(Turn)*.5*Load.High);
				const bool bOut = Way.Dot(Middle-Heart) > 0.;
				// (The engine draws the side its vertices run clockwise on.)
				T.Append({F.X, bOut ? F.Z : F.Y, bOut ? F.Y : F.Z});
				const FVector Skin = bOut ? Way : -Way;
				N[F.X] += Skin; N[F.Y] += Skin; N[F.Z] += Skin;
			}
		}
		for (int32 I = 0; I <= All; ++I) { const int32 A = I*(Round+1); N[A] = N[A+Round] = N[A]+N[A+Round]; }
		for (FVector& Each : N) { Each = Each.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector); }
	}

	void LoadShape(const ELoad Kind, FBuild& B, const uint32 Seed)
	{
		const SpaceCarry::FLoad& L = SpaceCarry::LoadOf(Kind);
		const double X = .5*L.Deep, Y = .5*L.Wide, H = L.High;
		static const FPaint Paints[] = {{{.055f,.115f,.145f},.05f,.52f}, {{.33f,.125f,.035f},.05f,.50f}, {{.16f,.18f,.17f},.05f,.55f}, {{.36f,.35f,.31f},.03f,.50f}, {{.075f,.13f,.085f},.05f,.56f}};
		const FPaint& Paint = Paints[Seed%5];
		static const FPaint Card{{.34f,.235f,.135f},0.f,.88f}, Tape{{.44f,.36f,.23f},0.f,.42f};
		switch (Kind)
		{
		case ELoad::Parcel: case ELoad::Carton:
		{
			const bool bSmall = Kind == ELoad::Parcel;
			const FPaint Board = Shade(Card, Seed, .16);
			B.Box(Board, {-X,-Y,0.}, {X,Y,H}, .45);
			// The flaps, and the tape over where they meet and down both ends.
			B.Box(Shade(Board, Seed+5, .08), {-X+.3,-Y+.3,H-.05}, {-.25,Y-.3,H+.14}, .05); B.Box(Shade(Board, Seed+9, .08), {.25,-Y+.3,H-.05}, {X-.3,Y-.3,H+.14}, .05);
			B.Box(Tape, {-2.4,-Y-.06,H+.02}, {2.4,Y+.06,H+.20}, .04);
			for (const double S : {-1., 1.}) { B.Box(Tape, {-2.4,S > 0. ? Y-.05 : -Y-.07,H-7.}, {2.4,S > 0. ? Y+.07 : -Y+.05,H+.1}, .03); }
			B.Box(Paper, {X-.05,-Y*.62,H*.36}, {X+.07,-Y*.08,H*.80}, .03); B.Box(Dark, {X+.02,-Y*.55,H*.44}, {X+.10,-Y*.32,H*.56}, .02);
			B.Box(Seed&2 ? Teal : Amber, {-X-.08,Y*.30,H*.55}, {-X+.05,Y*.66,H*.72}, .03);
			if (bSmall) { for (const double S : {-1., 1.}) { B.Box(Rubber, {-X-.12,S*Y*.55-.5,-.02}, {X+.12,S*Y*.55+.5,H+.24}, .1); } }
			break;
		}
		case ELoad::Tote:
			B.Box(Paint, {-X+1.2,-Y+1.2,0.}, {X-1.2,Y-1.2,H-3.}, 1.4);
			for (const double S : {-1., 1.})
			{
				for (int32 I = 0; I < 5; ++I) { const double At = Y*(-.72+.36*I); B.Box(Paint, {S > 0. ? X-1.6 : -X+.4,At-.8,2.}, {S > 0. ? X-.4 : -X+1.6,At+.8,H-6.5}, .5); }
				for (const double At : {-X*.62, X*.62}) { B.Box(Paint, {At-.8,S > 0. ? Y-1.6 : -Y+.4,2.}, {At+.8,S > 0. ? Y-.4 : -Y+1.6,H-6.5}, .5); }
				// The slot the fingers go into, and the lip over it.
				B.Box(Rubber, {-6.4,S > 0. ? Y-1.25 : -Y+.75,H-9.6}, {6.4,S > 0. ? Y-.75 : -Y+1.25,H-5.4}, .2);
				B.Box(Dark, {-7.4,S > 0. ? Y-1.4 : -Y-.6,H-5.6}, {7.4,S > 0. ? Y+.6 : -Y+1.4,H-3.4}, .6);
				B.Box(Steel, {S > 0. ? X-.9 : -X-.1,-Y*.5-1.8,H-6.}, {S > 0. ? X+.1 : -X+.9,-Y*.5+1.8,H-1.2}, .35); B.Box(Steel, {S > 0. ? X-.9 : -X-.1,Y*.5-1.8,H-6.}, {S > 0. ? X+.1 : -X+.9,Y*.5+1.8,H-1.2}, .35);
			}
			B.Box(Shade(Dark, Seed, .3), {-X,-Y,H-3.6}, {X,Y,H-.6}, 1.); B.Box(Shade(Dark, Seed, .3), {-X+2.6,-Y+2.6,H-1.}, {X-2.6,Y-2.6,H}, .5);
			B.Box(Paper, {X-1.25,-7.,H*.36}, {X-.95,3.,H*.62}, .06);
			break;
		case ELoad::Crate:
			B.Box(Paint, {-X+1.,-Y+1.,1.4}, {X-1.,Y-1.,H-1.}, .8);
			for (const double Sx : {-1., 1.}) for (const double Sy : {-1., 1.})
			{
				B.Box(Shade(Steel, Seed, .2), {Sx > 0. ? X-3.4 : -X,Sy > 0. ? Y-3.4 : -Y,0.}, {Sx > 0. ? X : -X+3.4,Sy > 0. ? Y : -Y+3.4,H}, .8);
			}
			for (const double Z : {2., H-1.6}) for (const double S : {-1., 1.})
			{
				B.Box(Shade(Steel, Seed+3, .2), {S > 0. ? X-1.6 : -X+.2,-Y+3.,Z-1.4}, {S > 0. ? X-.2 : -X+1.6,Y-3.,Z+1.4}, .4); B.Box(Shade(Steel, Seed+3, .2), {-X+3.,S > 0. ? Y-1.6 : -Y+.2,Z-1.4}, {X-3.,S > 0. ? Y-.2 : -Y+1.6,Z+1.4}, .4);
			}
			for (const double S : {-1., 1.})
			{
				// A bar to hook the fingers round, stood off the end.
				const double At = S*(Y+3.4);
				B.Rod(Rubber, {-6.8,At,26.4}, {6.8,At,26.4}, 1.35, 1.35);
				for (const double E : {-6.4, 6.4}) { B.Rod(Steel, {E,S*(Y-1.2),26.4}, {E,At+S*.4,26.4}, .8, .8); B.Box(Steel, {E-1.8,S > 0. ? Y-1.3 : -Y-.1,23.6}, {E+1.8,S > 0. ? Y+.1 : -Y+1.3,29.2}, .3); }
				B.Box(Dark, {S > 0. ? X-1.15 : -X+.75,-Y+7.,8.}, {S > 0. ? X-.75 : -X+1.15,Y-7.,H-9.}, .2);
			}
			B.Box(Teal, {X-.95,Y-12.,H-7.6}, {X-.65,Y-6.,H-6.6}, .1); B.Box(Dark, {-X+4.,-Y+4.,H-1.2}, {X-4.,Y-4.,H-.4}, .3);
			break;
		case ELoad::Case:
			B.Box(Paint, {-X,-Y,0.}, {X,Y,H*.60}, 1.8); B.Box(Shade(Paint, Seed+4, .12), {-X,-Y,H*.60+.5}, {X,Y,H}, 1.8); B.Box(Rubber, {-X+.7,-Y+.7,H*.56}, {X-.7,Y-.7,H*.66}, .3);
			for (int32 I = 0; I < 4; ++I) { const double At = Y*(-.66+.44*I); B.Box(Shade(Paint, Seed+7, .10), {-X-.35,At-1.7,1.6}, {X+.35,At+1.7,H-1.6}, .5); }
			for (const double At : {-Y*.44, Y*.44}) { B.Box(Steel, {X-.1,At-2.2,H*.48}, {X+.9,At+2.2,H*.74}, .4); }
			break;
		case ELoad::Trunk:
			B.Box(Paint, {-X+.8,-Y+.8,1.2}, {X-.8,Y-.8,H*.66}, 1.6); B.Box(Shade(Paint, Seed+4, .12), {-X+.8,-Y+.8,H*.66+.5}, {X-.8,Y-.8,H}, 1.8); B.Box(Rubber, {-X+1.4,-Y+1.4,H*.62}, {X-1.4,Y-1.4,H*.71}, .3);
			for (int32 I = 0; I < 5; ++I)
			{
				// Bands round it, and a latch on every other one.
				const double At = Y*(-.84+.42*I);
				B.Box(Shade(Steel, Seed, .2), {-X,At-2.2,0.}, {X,At+2.2,H*.65}, .5); B.Box(Shade(Steel, Seed, .2), {-X,At-2.2,H*.67}, {X,At+2.2,H+.5}, .5);
				if (I%2) { for (const double S : {-1., 1.}) { B.Box(Dark, {S > 0. ? X-.2 : -X-1.1,At-2.8,H*.54}, {S > 0. ? X+1.1 : -X+.2,At+2.8,H*.80}, .4); } }
			}
			for (const double S : {-1., 1.})
			{
				const double At = S*(Y+4.2);
				B.Rod(Rubber, {-7.,At,30.5}, {7.,At,30.5}, 1.4, 1.4);
				for (const double E : {-6.6, 6.6}) { B.Rod(Steel, {E,S*(Y-1.2),27.5}, {E,At+S*.4,30.5}, .85, .85); B.Box(Steel, {E-2.,S > 0. ? Y-1.4 : -Y-.1,24.}, {E+2.,S > 0. ? Y+.1 : -Y+1.4,30.5}, .3); }
			}
			break;
		case ELoad::Kit:
			B.Box(Shade(Paint, Seed, .10), {-X,-Y,0.}, {X,Y,11.5}, 1.2); B.Box(Paint, {-X+.4,-Y+.4,11.9}, {X-.4,Y-.4,18.2}, 1.4); B.Box(Rubber, {-X+.8,-Y+.8,11.2}, {X-.8,Y-.8,12.3}, .2);
			for (const double S : {-1., 1.})
			{
				B.Box(Steel, {X-.1,S*Y*.55-2.1,9.}, {X+.8,S*Y*.55+2.1,14.6}, .35); B.Box(Dark, {-X-.05,S*Y*.5-7.,3.}, {-X+.3,S*Y*.5+7.,8.6}, .1);
				B.Rod(Steel, {0.,S*13.5,17.6}, {0.,S*12.2,25.4}, .75, .75); B.Box(Rubber, {-X-.2,S > 0. ? Y-2.4 : -Y-.2,-.1}, {X+.2,S > 0. ? Y+.2 : -Y+2.4,2.4}, .5);
			}
			B.Rod(Rubber, {0.,-13.,25.4}, {0.,13.,25.4}, 1.35, 1.35);
			break;
		case ELoad::Pallet: case ELoad::Tow:
		{
			// A deck with a rim, two long field shoes beneath, and a bar on two raked posts.
			B.Box(Shade(Steel, Seed, .15), {-X,-Y,5.}, {X,Y,9.5}, 1.2); B.Box(Rubber, {-X+3.,-Y+3.,9.}, {X-3.,Y-3.,10.2}, .4);
			for (int32 I = 0; I < 5; ++I) { const double At = X*(-.72+.36*I); B.Box(Dark, {At-1.2,-Y+6.,10.}, {At+1.2,Y-6.,10.7}, .3); }
			for (const double S : {-1., 1.})
			{
				B.Box(Dark, {-X+6.,S*Y*.62-9.,.6}, {X-6.,S*Y*.62+9.,5.6}, 1.6); B.Box(Teal, {-X+12.,S*Y*.62-5.5,.3}, {X-12.,S*Y*.62+5.5,.9}, .2);
				B.Box(Paint, {-X-.6,S > 0. ? Y-1.6 : -Y-.6,4.6}, {X+.6,S > 0. ? Y+.6 : -Y+1.6,10.4}, .5);
				B.Rod(Steel, {-X+3.,S*(Y-7.),9.}, {-X-4.,S*(Y-8.),58.}, 1.7, 1.6); B.Rod(Steel, {-X-4.,S*(Y-8.),58.}, {-X-SpaceCarry::BarOut,S*(Y-9.),98.}, 1.6, 1.5);
				B.Box(Paint, {-X-.5,S*(Y-7.)-2.6,8.}, {-X+6.,S*(Y-7.)+2.6,13.}, .7);
			}
			B.Rod(Steel, {-X-2.4,-Y+8.,46.}, {-X-2.4,Y-8.,46.}, 1.1, 1.1);
			B.Rod(Rubber, {-X-SpaceCarry::BarOut,-Y+8.,98.}, {-X-SpaceCarry::BarOut,Y-8.,98.}, 1.7, 1.7);
			B.Box(Dark, {-X-SpaceCarry::BarOut-2.6,-5.,95.6}, {-X-SpaceCarry::BarOut+3.,5.,101.}, .8); B.Box(Teal, {-X-SpaceCarry::BarOut-2.2,-3.4,100.6}, {-X-SpaceCarry::BarOut+1.6,1.,101.3}, .2);
			break;
		}
		default: break;
		}
	}
}

USceneComponent* SpaceDailyProps::MakeLoad(const SpaceCarry::ELoad Load, AActor& Owner, USceneComponent* Parent, const uint32 Seed)
{
	FBuild Build;
	if (Load != ELoad::Sack)
	{
		LoadShape(Load, Build, Seed);
		USceneComponent* Made = Build.Parts.IsEmpty() ? nullptr : Build.Finish(Owner, Parent);
		if (Made && (Load == ELoad::Pallet || Load == ELoad::Tow))
		{
			// Never empty: what else would they push it for.
			struct FOn { ELoad Kind; double X, Y, Z, Yaw; };
			static const FOn Stacks[3][4] = {
				{{ELoad::Crate, 18., -8., 10.7, 0.}, {ELoad::Carton, -26., 10., 10.7, 4.}, {ELoad::Tote, 17., -6., 46.7, -3.}, {ELoad::Parcel, -27., 8., 40.7, 12.}},
				{{ELoad::Tote, 30., 0., 10.7, 0.}, {ELoad::Tote, -9., 1., 10.7, 2.}, {ELoad::Case, 28., 2., 40.7, -5.}, {ELoad::Carton, -10., -4., 40.7, 6.}},
				{{ELoad::Sack, 33., 0., 10.7, 2.}, {ELoad::Sack, 2., 2., 10.7, -3.}, {ELoad::Sack, 18., 1., 27.2, 4.}, {ELoad::Carton, -31., 4., 10.7, 0.}}};
			int32 Which = 0;
			for (const FOn& On : Stacks[Seed%3])
			{
				if (USceneComponent* One = MakeLoad(On.Kind, Owner, Made, Seed*7u+static_cast<uint32>(++Which)*131u)) { One->SetRelativeLocationAndRotation(FVector(On.X, On.Y, On.Z), FRotator(0., On.Yaw, 0.)); }
			}
		}
		return Made;
	}
	static const FPaint Cloths[] = {{{.165f,.122f,.070f},0.f,.95f}, {{.128f,.118f,.080f},0.f,.95f}, {{.215f,.172f,.112f},0.f,.95f}};
	FBuild::FPart& Part = Build.Of(Shade(Cloths[Seed%3], Seed/3, .15));
	SackSkin(0., Seed, Part.V, Part.N, Part.UV, Part.T);
	USceneComponent* Made = Build.Finish(Owner, Parent);
	Made->ComponentTags = {TEXT("sack"), FName(*FString::Printf(TEXT("%u"), Seed)), TEXT("0")};
	return Made;
}

void SpaceDailyProps::BendSack(USceneComponent* Sack, const double Bent)
{
	UProceduralMeshComponent* Mesh = Cast<UProceduralMeshComponent>(Sack);
	if (!Mesh || Mesh->ComponentTags.Num() < 3 || Mesh->ComponentTags[0] != TEXT("sack")) { return; }
	// (Only when it has changed enough to see.)
	const FName Now(*FString::FromInt(FMath::RoundToInt32(Bent*60.)));
	if (Mesh->ComponentTags[2] == Now) { return; }
	Mesh->ComponentTags[2] = Now;
	TArray<FVector> V, N; TArray<FVector2D> UV; TArray<int32> T;
	SackSkin(Bent, static_cast<uint32>(FCString::Strtoui64(*Mesh->ComponentTags[1].ToString(), nullptr, 10)), V, N, UV, T);
	Mesh->UpdateMeshSection_LinearColor(0, V, N, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
}

bool SpaceDailyProps::Ready(const EItem Item)
{
	if (Item == EItem::Tray) { const bool bMug = Ready(EItem::Mug), bBowl = Ready(EItem::Bowl); return bMug && bBowl; }
	const FName Name = Model(Item);
	if (Name.IsNone()) { return true; }
	// (Kept for good: there are ten of them, and somebody always has one.)
	static TMap<FName, TSharedPtr<FStreamableHandle>> Asked;
	TSharedPtr<FStreamableHandle>* Known = Asked.Find(Name);
	if (!Known)
	{
		FSpaceHeldPropMountSpec Spec;
		if (!SpaceMetaHuman::FindHeldPropMountSpec(Name, Spec) || !Spec.MeshPath) { return false; }
		Known = &Asked.Add(Name, UAssetManager::GetStreamableManager().RequestAsyncLoad(FSoftObjectPath(Spec.MeshPath)));
	}
	return Known->IsValid() && (*Known)->HasLoadCompleted();
}

void SpaceDailyProps::Remove(USceneComponent* Thing)
{
	if (!Thing) { return; }
	TArray<USceneComponent*> Parts;
	Thing->GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts) { if (Part) { Part->DestroyComponent(); } }
	Thing->DestroyComponent();
}

USceneComponent* SpaceDailyProps::Make(const EItem Item, AActor& Owner, const uint32 Seed)
{
	FBuild Build;
	if (Shape(Item, Build, Seed))
	{
		USceneComponent* Made = Build.Finish(Owner, Owner.GetRootComponent());
		if (Item == EItem::Tray)
		{
			const struct { EItem Item; FVector At; } Stand[] = {{EItem::Mug, {4.7, -5.4, .8}}, {EItem::Bowl, {6.1, 7.5, .8}}};
			for (const auto& Each : Stand)
			{
				if (USceneComponent* Vessel = Make(Each.Item, Owner, Seed))
				{
					Vessel->AttachToComponent(Made, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
					Vessel->SetRelativeLocation(Each.At);
					Vessel->ComponentTags.Add(Each.Item == EItem::Mug ? TEXT("mug") : TEXT("bowl"));
				}
			}
		}
		return Made;
	}
	FSpaceHeldPropMountSpec Spec;
	const FName Name = Model(Item);
	if (Name.IsNone() || !SpaceMetaHuman::FindHeldPropMountSpec(Name, Spec) || !Spec.MeshPath) { return nullptr; }
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, Spec.MeshPath);
	if (!Mesh) { return nullptr; }
	USceneComponent* Holder = NewObject<USceneComponent>(&Owner);
	Holder->SetMobility(EComponentMobility::Movable);
	Holder->SetupAttachment(Owner.GetRootComponent());
	Holder->RegisterComponent();
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(&Owner);
	Part->SetStaticMesh(Mesh);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCanEverAffectNavigation(false);
	Part->SetupAttachment(Holder);
	Part->SetRelativeScale3D(Spec.RelativeScale);
	if (Item == EItem::Crate)
	{
		// Stood on the middle of its underside, whatever the model is measured from.
		const FBox Bounds = Mesh->GetBoundingBox();
		const FVector C = Bounds.GetCenter();
		const FVector Size = Bounds.GetSize()*Spec.RelativeScale;
		Part->SetRelativeRotation(Size.Y > Size.X ? FRotator(0.,90.,0.) : FRotator::ZeroRotator);
		Part->SetRelativeLocation(-Part->GetRelativeRotation().RotateVector(FVector(C.X, C.Y, Bounds.Min.Z)*Spec.RelativeScale));
	}
	Part->RegisterComponent();
	return Holder;
}

void SpaceDailyProps::Load(USceneComponent* Tray, const bool bMug, const bool bBowl)
{
	for (USceneComponent* Vessel : Tray->GetAttachChildren())
	{
		if (Vessel && Vessel->ComponentHasTag(TEXT("mug"))) { Vessel->SetVisibility(bMug, true); }
		else if (Vessel && Vessel->ComponentHasTag(TEXT("bowl"))) { Vessel->SetVisibility(bBowl, true); }
	}
}

FTransform SpaceDailyProps::InHand(const EItem Item, const bool bRight)
{
	const SpaceDaily::FGrip& Grip = SpaceDaily::GripOf(Item);
	// The hand bones: +X from the fingers to the wrist and +Y out of the palm on the right, the other way about on the left; +Z the thumb of the right.
	const double Way = bRight ? 1. : -1.;
	const auto Of = [Way](const SpaceDaily::FVec& V) { return FVector(-V.X, V.Y, V.Z)*Way; };
	return FTransform(FRotationMatrix::MakeFromZX(Of(Grip.Z), Of(Grip.X)).ToQuat(), Of({7.012, 2.049, 0.})+Of(Grip.At));
}

void SpaceDailyProps::Stream(USceneComponent* Bottle, const double Flow, const FVector& Into, const FVector& Up)
{
	if (!Bottle) { return; }
	USceneComponent* Run = nullptr;
	for (USceneComponent* Child : Bottle->GetAttachChildren()) { if (Child && Child->ComponentHasTag(TEXT("stream"))) { Run = Child; break; } }
	if (!Run)
	{
		if (Flow <= .01) { return; }
		// (A metre long, drawn out to whatever the drop is.)
		FBuild Build;
		Build.Rod({{.42f,.17f,.03f}, 0.f, .06f}, {0.,0.,-100.}, {0.,0.,0.}, .24, .42);
		Run = Build.Finish(*Bottle->GetOwner(), Bottle);
		if (!Run) { return; }
		Run->ComponentTags.Add(TEXT("stream"));
		Run->SetUsingAbsoluteRotation(true); Run->SetUsingAbsoluteScale(true);
	}
	// Over the lowest point of the lip.
	const FVector Along = Bottle->GetComponentQuat().GetAxisZ(), Low = -FVector::VectorPlaneProject(Up, Along).GetSafeNormal();
	const FVector Lip = Bottle->GetComponentLocation()+Along*28.7+Low*1.1;
	const double Drop = FVector::DotProduct(Lip-Into, Up);
	const bool bRuns = Flow > .01 && Drop > .5;
	Run->SetVisibility(bRuns, true);
	if (!bRuns) { return; }
	Run->SetWorldLocationAndRotation(Lip, FRotationMatrix::MakeFromZ(Up).ToQuat());
	const double Thick = FMath::Lerp(.45, 1., Flow);
	Run->SetWorldScale3D(FVector(Thick, Thick, Drop*FMath::Min(1., Flow*1.5)*.01));
}

void SpaceDailyProps::Shine(USceneComponent* Thing, const EItem Item, const bool bOn, const double Seconds)
{
	// (Glows are in nits, and white paper in the sun is eight thousand: at sixty nobody ever saw the flame by day, nor a spark.)
	static const bool bPriorArc = FParse::Param(FCommandLine::Get(), TEXT("PriorArc"));
	ASpaceEffects* Show = bOn && !bPriorArc && (Item == EItem::Torch || Item == EItem::Grinder) ? ASpaceEffects::Get(Thing) : nullptr;
	const double Beat24 = FMath::Frac(FMath::Sin(FMath::FloorToDouble(Seconds*24.)*12.9898)*43758.5453);
	if (Thing && Item == EItem::Grinder)
	{
		// Sparks off the lower edge of the disc, thrown down and along the wall, no two frames alike.
		USceneComponent* Fan = nullptr;
		for (USceneComponent* Child : Thing->GetAttachChildren()) { if (Child && Child->ComponentHasTag(TEXT("sparks"))) { Fan = Child; break; } }
		if (!Fan)
		{
			if (!bOn) { return; }
			FBuild Build;
			for (int32 I = 0; I < 22; ++I)
			{
				const double A = FMath::DegreesToRadians(-24.+3.1*((I*7)%17)), Near = 1.+(I*5)%9, Far = Near+4.+(I*11)%23;
				const FVector Way(FMath::Sin(A)*.8-.35, FMath::Cos(A), -.12-.05*(I%5));
				Build.Rod({{1.f,.55f,.18f}, 0.f, .5f, {26.f,10.f,2.2f}}, Way*Near, Way*Far, .10, .04, 5);
			}
			Fan = Build.Finish(*Thing->GetOwner(), Thing);
			Fan->ComponentTags.Add(TEXT("sparks"));
			UPointLightComponent* Glow = NewObject<UPointLightComponent>(Thing->GetOwner());
			Glow->SetMobility(EComponentMobility::Movable); Glow->SetupAttachment(Fan); Glow->SetCastShadows(false);
			Glow->SetIntensityUnits(ELightUnits::Candelas); Glow->SetAttenuationRadius(170.f); Glow->SetLightColor(FLinearColor(1.f,.55f,.2f)); Glow->SetIntensity(2.4f);
			Glow->SetRelativeLocation(FVector(0.,6.,-3.)); Glow->RegisterComponent();
		}
		Fan->SetVisibility(bOn, true);
		const double Beat = FMath::Frac(FMath::Sin(FMath::FloorToDouble(Seconds*24.)*12.9898)*43758.5453);
		Fan->SetRelativeLocationAndRotation(FVector(15.,6.,4.4), FRotator(0.,-7.+14.*Beat,0.));
		Fan->SetRelativeScale3D(FVector(1., .55+.8*Beat, 1.));
		if (Show && Beat24 > .35)
		{
			const FTransform At = Thing->GetComponentTransform();
			const FVector Way = At.TransformVectorNoScale(FVector(-.3, .95, -.15));
			Show->Sparks(At.TransformPosition(FVector(15.,8.,4.)), Way, 1, 260., Way*160., .10);
		}
		return;
	}
	if (!Thing || (Item != EItem::Torch && Item != EItem::Lamp)) { return; }
	UPointLightComponent* Light = nullptr;
	for (USceneComponent* Child : Thing->GetAttachChildren()) { if ((Light = Cast<UPointLightComponent>(Child)) != nullptr) { break; } }
	if (!Light)
	{
		if (!bOn) { return; }
		Light = NewObject<UPointLightComponent>(Thing->GetOwner());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetupAttachment(Thing);
		// (Behind the shield their face is in its shade.)
		Light->SetCastShadows(Item == EItem::Torch && !bPriorArc);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetAttenuationRadius(Item == EItem::Torch ? 260.f : 190.f);
		Light->SetSourceRadius(.6f);
		Light->SetLightColor(Item == EItem::Torch ? FLinearColor(.55f,.75f,1.f) : FLinearColor(1.f,.93f,.82f));
		Light->SetRelativeLocation(Item == EItem::Torch ? FVector(23.,0.,3.4) : FVector(0.,0.,16.));
		Light->RegisterComponent();
		if (Item == EItem::Torch)
		{
			// The point of the flame itself.
			FBuild Build;
			Build.Lathe({{.8f,.9f,1.f}, 0.f, .5f, {30.f,42.f,60.f}}, {{0.,-.5}, {.34,-.2}, {.30,.3}, {0.,1.9}}, FTransform(FRotationMatrix::MakeFromZ(FVector(1.,0.,-.18)).ToQuat(), FVector(21.2,0.,2.9)), 10);
			Build.Finish(*Thing->GetOwner(), Light)->SetWorldTransform(Thing->GetComponentTransform());
		}
	}
	const double Flick = Item == EItem::Torch ? .72+.28*FMath::Sin(Seconds*71.)*FMath::Sin(Seconds*43.+1.) : 1.;
	Light->SetIntensity(bOn ? static_cast<float>((Item == EItem::Torch ? 9. : 2.6)*Flick) : 0.f);
	Light->SetVisibility(bOn, true);
	if (Show && Item == EItem::Torch)
	{
		// The arc: a point too bright to look at, its blue on whatever is near, and drops of metal falling from it.
		const FTransform At = Thing->GetComponentTransform();
		const FVector Tip = At.TransformPosition(FVector(22.4,0.,2.7)), Up = Thing->GetOwner() ? Thing->GetOwner()->GetActorUpVector() : FVector::UpVector;
		Show->Glint(Tip, 2.6, FLinearColor(210000.f,240000.f,300000.f)*Flick, 2.2);
		Show->Glint(Tip, 11., FLinearColor(9000.f,15000.f,30000.f)*Flick, 3.);
		if (Beat24 > .62) { Show->Sparks(Tip, -Up, 1, 90., -Up*70., .09); }
		Light->SetIntensity(static_cast<float>(300.*Flick));
	}
}
