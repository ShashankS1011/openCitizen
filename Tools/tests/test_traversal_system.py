#!/usr/bin/env python3
"""GASP Vault / Hurdle / Mantle Traversal System Verification Suite.

`Tools/tests/test_traversal_system.py`

Validates:
  1. Static C++ / UHT hygiene & Clang 20 `-Werror` compliance across:
       - `Source/SpaceGame/Public/SpaceTraversalSystem.h`
       - `Source/SpaceGame/Private/SpaceTraversalSystem.cpp`
       - `Source/SpaceGame/Private/Tests/SpaceTraversalSystemTest.cpp`
  2. 100% ergonomic alignment with `Content/Animation/SmartObjects/ergonomic_standards.json`
     and standardized barricade/hurdle/vault/mantle/step-up height & depth bands.
  3. 100% On-Disk GASP Asset Verification:
       - Extracts EVERY `/Game/Animation/MetaHuman/Retargeted/...` clip path literal referenced
         in `SpaceTraversalSystem.cpp` and `SpaceTraversalSystemTest.cpp`.
       - Asserts EVERY SINGLE referenced clip exists as a real non-empty `.uasset` file on disk!
       - Asserts ALL 44 on-disk GASP traversal + unarmed jump clips under
         `Content/Animation/MetaHuman/Retargeted/Locomotion/Jog/` (38 Traversal + 6 Jump)
         AND all 12 armed Pistol/Rifle jump clips under `Combat/Rifle/` are cataloged (56 total).
  4. Native `clang++ -std=c++20 -Wall -Wextra -Werror -Wshadow -Wswitch -Wunused-parameter
     -Wunused-variable -Wsign-conversion` compilation AND live execution of
     `SpaceTraversalSystem.cpp` + `SpaceTraversalSystemTest.cpp` against minimal UE 5.8 shims!

Usage:
    python3 Tools/tests/test_traversal_system.py -v
    python3 -m unittest Tools/tests/test_traversal_system.py -v
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TRAVERSAL_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceTraversalSystem.h"
TRAVERSAL_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceTraversalSystem.cpp"
TRAVERSAL_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceTraversalSystemTest.cpp"
ERGONOMIC_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
CONTENT_DIR = REPO_ROOT / "Content"
RETARGETED_DIR = CONTENT_DIR / "Animation" / "MetaHuman" / "Retargeted"
JOG_RETARGETED_DIR = RETARGETED_DIR / "Locomotion" / "Jog"
RIFLE_RETARGETED_DIR = RETARGETED_DIR / "Combat" / "Rifle"

CLIP_PATH_RE = re.compile(r"/Game/Animation/MetaHuman/Retargeted/[A-Za-z0-9_/-]+")


def strip_cpp_comments_and_strings(src: str) -> str:
    """Strip C++ comments and literal contents for accurate brace/syntax inspection."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            out.append(quote)
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            if i < n:
                out.append(quote)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def parse_cpp_enum(src: str, enum_name: str) -> list[str]:
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", src, re.S)
    if not m:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    body = re.sub(r"//.*", "", m.group(1))
    return [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]


def parse_inline_constexpr_float(src: str, name: str) -> float:
    m = re.search(rf"inline\s+constexpr\s+float\s+{re.escape(name)}\s*=\s*([+-]?[0-9.]+)f?\s*;", src)
    if not m:
        raise AssertionError(f"Could not find `inline constexpr float {name} = ...;`")
    return float(m.group(1))


def ue_path_to_uasset(ue_path: str) -> Path:
    if not ue_path.startswith("/Game/"):
        raise ValueError(f"Expected /Game/ asset path, got: {ue_path}")
    rel = ue_path[len("/Game/") :]
    return CONTENT_DIR / f"{rel}.uasset"


UE_SHIM_HEADER = r"""#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

using int32 = std::int32_t;
using uint8 = std::uint8_t;
using uint32 = std::uint32_t;
using TCHAR = char;

#define SPACEGAME_API
#define UENUM(...)
#define USTRUCT(...)
#define UCLASS(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define GENERATED_BODY()
#define TEXT(x) x
#define SCENE_QUERY_STAT(x) #x
#define UE_ARRAY_COUNT(arr) (static_cast<int32>(std::size(arr)))
#define WITH_DEV_AUTOMATION_TESTS 1

inline constexpr int32 INDEX_NONE = -1;
inline constexpr double UE_SMALL_NUMBER = 1.0e-8;
inline constexpr double UE_PI = 3.14159265358979323846;

struct FName
{
	std::string Value;
	FName() = default;
	explicit FName(const char* InStr) : Value(InStr ? InStr : "") {}
	bool operator==(const FName& Other) const { return Value == Other.Value; }
	bool operator!=(const FName& Other) const { return Value != Other.Value; }
};

inline const FName NAME_None;

struct FString
{
	std::string Data;
	FString() = default;
	FString(const char* InStr) : Data(InStr ? InStr : "") {}
	FString(std::string InStr) : Data(std::move(InStr)) {}
	const char* operator*() const { return Data.c_str(); }
	bool IsEmpty() const { return Data.empty(); }
	bool operator==(const FString& Other) const { return Data == Other.Data; }
	bool operator!=(const FString& Other) const { return Data != Other.Data; }
	bool operator==(const char* Other) const { return Data == (Other ? Other : ""); }
	bool operator!=(const char* Other) const { return !(*this == Other); }
};

namespace FMath
{
	template <typename T>
	T Clamp(T Val, T MinVal, T MaxVal) { return std::max(MinVal, std::min(Val, MaxVal)); }
	template <typename T>
	T Max(T A, T B) { return (A > B) ? A : B; }
	template <typename T>
	T Min(T A, T B) { return (A < B) ? A : B; }
	template <typename T>
	T Abs(T V) { return std::abs(V); }
	template <typename T, typename U>
	T Lerp(const T& A, const T& B, U Alpha) { return A + (B - A) * Alpha; }
	inline double Cos(double V) { return std::cos(V); }
	inline double Sin(double V) { return std::sin(V); }
	inline double Acos(double V) { return std::acos(V); }
	inline double Atan2(double Y, double X) { return std::atan2(Y, X); }
	inline double Asin(double V) { return std::asin(Clamp(V, -1.0, 1.0)); }
	inline double DegreesToRadians(double Deg) { return Deg * (UE_PI / 180.0); }
	inline double RadiansToDegrees(double Rad) { return Rad * (180.0 / UE_PI); }
	inline bool IsNearlyEqual(float A, float B, float Tol = 1.0e-4f) { return std::abs(A - B) <= Tol; }
	inline bool IsNearlyZero(float V, float Tol = 1.0e-4f) { return std::abs(V) <= Tol; }
}

struct FVector
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;

	static const FVector ZeroVector;
	static const FVector UpVector;
	static const FVector ForwardVector;
	static const FVector RightVector;

	FVector() = default;
	FVector(double InX, double InY, double InZ) : X(InX), Y(InY), Z(InZ) {}

	FVector operator+(const FVector& O) const { return FVector(X + O.X, Y + O.Y, Z + O.Z); }
	FVector operator-(const FVector& O) const { return FVector(X - O.X, Y - O.Y, Z - O.Z); }
	FVector operator-() const { return FVector(-X, -Y, -Z); }
	FVector operator*(double S) const { return FVector(X * S, Y * S, Z * S); }

	double SizeSquared() const { return X * X + Y * Y + Z * Z; }
	double Size() const { return std::sqrt(SizeSquared()); }
	bool IsNearlyZero(double Tol = 1.0e-4) const { return SizeSquared() <= Tol * Tol; }

	FVector GetSafeNormal(double Tol = UE_SMALL_NUMBER, const FVector& Fallback = ZeroVector) const
	{
		const double Sq = SizeSquared();
		if (Sq <= Tol * Tol)
		{
			return Fallback;
		}
		const double Inv = 1.0 / std::sqrt(Sq);
		return FVector(X * Inv, Y * Inv, Z * Inv);
	}

	static double DotProduct(const FVector& A, const FVector& B) { return A.X * B.X + A.Y * B.Y + A.Z * B.Z; }
	static FVector CrossProduct(const FVector& A, const FVector& B)
	{
		return FVector(
			A.Y * B.Z - A.Z * B.Y,
			A.Z * B.X - A.X * B.Z,
			A.X * B.Y - A.Y * B.X);
	}
	static double DistSquared(const FVector& A, const FVector& B) { return (A - B).SizeSquared(); }
	static double Dist(const FVector& A, const FVector& B) { return (A - B).Size(); }
};

inline const FVector FVector::ZeroVector(0.0, 0.0, 0.0);
inline const FVector FVector::UpVector(0.0, 0.0, 1.0);
inline const FVector FVector::ForwardVector(1.0, 0.0, 0.0);
inline const FVector FVector::RightVector(0.0, 1.0, 0.0);

struct FQuat;

struct FRotator
{
	double Pitch = 0.0;
	double Yaw = 0.0;
	double Roll = 0.0;
	static const FRotator ZeroRotator;
	FRotator() = default;
	FRotator(double InPitch, double InYaw, double InRoll) : Pitch(InPitch), Yaw(InYaw), Roll(InRoll) {}
	FQuat Quaternion() const;
};
inline const FRotator FRotator::ZeroRotator(0.0, 0.0, 0.0);

struct FQuat
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;
	double W = 1.0;

	static const FQuat Identity;

	FQuat() = default;
	FQuat(double InX, double InY, double InZ, double InW) : X(InX), Y(InY), Z(InZ), W(InW) {}

	FQuat GetNormalized() const
	{
		const double Sq = X * X + Y * Y + Z * Z + W * W;
		if (Sq <= UE_SMALL_NUMBER)
		{
			return Identity;
		}
		const double Inv = 1.0 / std::sqrt(Sq);
		return FQuat(X * Inv, Y * Inv, Z * Inv, W * Inv);
	}

	static FQuat Slerp(const FQuat& Q1, const FQuat& Q2, double Alpha)
	{
		double Dot = Q1.X * Q2.X + Q1.Y * Q2.Y + Q1.Z * Q2.Z + Q1.W * Q2.W;
		FQuat B = Q2;
		if (Dot < 0.0)
		{
			Dot = -Dot;
			B = FQuat(-Q2.X, -Q2.Y, -Q2.Z, -Q2.W);
		}
		if (Dot > 0.9995)
		{
			return FQuat(
				Q1.X + (B.X - Q1.X) * Alpha,
				Q1.Y + (B.Y - Q1.Y) * Alpha,
				Q1.Z + (B.Z - Q1.Z) * Alpha,
				Q1.W + (B.W - Q1.W) * Alpha).GetNormalized();
		}
		const double Theta = std::acos(FMath::Clamp(Dot, -1.0, 1.0));
		const double SinTheta = std::sin(Theta);
		const double S0 = std::sin((1.0 - Alpha) * Theta) / SinTheta;
		const double S1 = std::sin(Alpha * Theta) / SinTheta;
		return FQuat(
			S0 * Q1.X + S1 * B.X,
			S0 * Q1.Y + S1 * B.Y,
			S0 * Q1.Z + S1 * B.Z,
			S0 * Q1.W + S1 * B.W).GetNormalized();
	}

	FRotator Rotator() const
	{
		const double SinP = 2.0 * (W * Y - Z * X);
		const double PitchRad = FMath::Asin(SinP);
		const double YawRad = FMath::Atan2(2.0 * (W * Z + X * Y), 1.0 - 2.0 * (Y * Y + Z * Z));
		const double RollRad = FMath::Atan2(2.0 * (W * X + Y * Z), 1.0 - 2.0 * (X * X + Y * Y));
		return FRotator(
			FMath::RadiansToDegrees(PitchRad),
			FMath::RadiansToDegrees(YawRad),
			FMath::RadiansToDegrees(RollRad));
	}
};
inline const FQuat FQuat::Identity(0.0, 0.0, 0.0, 1.0);

inline FQuat FRotator::Quaternion() const
{
	const double HalfP = FMath::DegreesToRadians(Pitch) * 0.5;
	const double HalfY = FMath::DegreesToRadians(Yaw) * 0.5;
	const double HalfR = FMath::DegreesToRadians(Roll) * 0.5;
	const double CP = std::cos(HalfP), SP = std::sin(HalfP);
	const double CY = std::cos(HalfY), SY = std::sin(HalfY);
	const double CR = std::cos(HalfR), SR = std::sin(HalfR);
	return FQuat(
		SR * CP * CY - CR * SP * SY,
		CR * SP * CY + SR * CP * SY,
		CR * CP * SY - SR * SP * CY,
		CR * CP * CY + SR * SP * SY).GetNormalized();
}

struct FMatrix
{
	double M[4][4] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}};

	FQuat ToQuat() const
	{
		const double Trace = M[0][0] + M[1][1] + M[2][2];
		if (Trace > 0.0)
		{
			const double S = std::sqrt(Trace + 1.0) * 2.0;
			return FQuat(
				(M[1][2] - M[2][1]) / S,
				(M[2][0] - M[0][2]) / S,
				(M[0][1] - M[1][0]) / S,
				0.25 * S).GetNormalized();
		}
		if (M[0][0] > M[1][1] && M[0][0] > M[2][2])
		{
			const double S = std::sqrt(1.0 + M[0][0] - M[1][1] - M[2][2]) * 2.0;
			return FQuat(
				0.25 * S,
				(M[0][1] + M[1][0]) / S,
				(M[2][0] + M[0][2]) / S,
				(M[1][2] - M[2][1]) / S).GetNormalized();
		}
		if (M[1][1] > M[2][2])
		{
			const double S = std::sqrt(1.0 + M[1][1] - M[0][0] - M[2][2]) * 2.0;
			return FQuat(
				(M[0][1] + M[1][0]) / S,
				0.25 * S,
				(M[1][2] + M[2][1]) / S,
				(M[2][0] - M[0][2]) / S).GetNormalized();
		}
		const double S = std::sqrt(1.0 + M[2][2] - M[0][0] - M[1][1]) * 2.0;
		return FQuat(
			(M[2][0] + M[0][2]) / S,
			(M[1][2] + M[2][1]) / S,
			0.25 * S,
			(M[0][1] - M[1][0]) / S).GetNormalized();
	}
};

struct FRotationMatrix
{
	static FMatrix MakeFromXZ(const FVector& XAxis, const FVector& ZAxis)
	{
		const FVector NewX = XAxis.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector NewY = FVector::CrossProduct(ZAxis, NewX).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector NewZ = FVector::CrossProduct(NewX, NewY).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		FMatrix Out;
		Out.M[0][0] = NewX.X; Out.M[0][1] = NewX.Y; Out.M[0][2] = NewX.Z;
		Out.M[1][0] = NewY.X; Out.M[1][1] = NewY.Y; Out.M[1][2] = NewY.Z;
		Out.M[2][0] = NewZ.X; Out.M[2][1] = NewZ.Y; Out.M[2][2] = NewZ.Z;
		return Out;
	}
};

template <typename T>
class TArray
{
public:
	std::vector<T> Items;
	void Reserve(int32 N) { Items.reserve(static_cast<std::size_t>(N)); }
	void Reset() { Items.clear(); }
	void Add(const T& V) { Items.push_back(V); }
	int32 Num() const { return static_cast<int32>(Items.size()); }
	T& operator[](int32 Idx) { return Items[static_cast<std::size_t>(Idx)]; }
	const T& operator[](int32 Idx) const { return Items[static_cast<std::size_t>(Idx)]; }
	auto begin() { return Items.begin(); }
	auto end() { return Items.end(); }
	auto begin() const { return Items.begin(); }
	auto end() const { return Items.end(); }
};

template <typename Sig>
using TFunction = std::function<Sig>;

class AActor {};

struct FHitResult
{
	bool bBlockingHit = false;
	FVector ImpactPoint = FVector::ZeroVector;
	FVector ImpactNormal = FVector::ForwardVector;
};

enum ECollisionChannel
{
	ECC_WorldStatic = 0
};

struct FCollisionQueryParams
{
	bool bReturnPhysicalMaterial = false;
	FCollisionQueryParams(const char* /*Tag*/, bool /*bComplex*/, const AActor* /*Ignore*/) {}
};

class UWorld
{
public:
	bool LineTraceSingleByChannel(
		FHitResult& /*OutHit*/,
		const FVector& /*Start*/,
		const FVector& /*End*/,
		ECollisionChannel /*Channel*/,
		const FCollisionQueryParams& /*Params*/) const
	{
		return false;
	}
};
"""

AUTOMATION_SHIM_HEADER = r"""#pragma once
#include "CoreMinimal.h"

namespace EAutomationTestFlags
{
	inline constexpr uint32 EditorContext = 1u;
	inline constexpr uint32 ProductFilter = 2u;
}

struct FAutomationTestBase
{
	int32 Failures = 0;
	int32 Checks = 0;

	bool TestTrue(const char* What, bool Cond)
	{
		++Checks;
		if (!Cond)
		{
			++Failures;
			std::fprintf(stderr, "FAIL [TestTrue]: %s\n", What);
		}
		return Cond;
	}

	bool TestFalse(const char* What, bool Cond)
	{
		++Checks;
		if (Cond)
		{
			++Failures;
			std::fprintf(stderr, "FAIL [TestFalse]: %s\n", What);
		}
		return !Cond;
	}

	template <typename A, typename B>
	bool TestEqual(const char* What, const A& Actual, const B& Expected)
	{
		++Checks;
		if (!(Actual == Expected))
		{
			++Failures;
			std::fprintf(stderr, "FAIL [TestEqual]: %s\n", What);
			return false;
		}
		return true;
	}
};

#define IMPLEMENT_SIMPLE_AUTOMATION_TEST(TClass, PrettyName, TFlags) \
	struct TClass : public FAutomationTestBase \
	{ \
		bool RunTest(const FString& Parameters); \
	}; \
	static TClass GTestInstance_##TClass; \
	extern "C" int RunSpaceTraversalAutomationTest() \
	{ \
		const bool bOk = GTestInstance_##TClass.RunTest(FString("")); \
		std::printf("CHECKS=%d FAILURES=%d OK=%d\n", GTestInstance_##TClass.Checks, GTestInstance_##TClass.Failures, bOk ? 1 : 0); \
		return (bOk && GTestInstance_##TClass.Failures == 0) ? 0 : 1; \
	}
"""

MOCK_ANIM_INSTANCE_HEADER = r"""#pragma once
#include "CoreMinimal.h"

enum class ESpaceStance : uint8
{
	Unarmed,
	Pistol,
	Rifle,
};
"""

RUNNER_MAIN_CPP = r"""extern "C" int RunSpaceTraversalAutomationTest();
int main()
{
	return RunSpaceTraversalAutomationTest();
}
"""


class TestSpaceTraversalSystem(unittest.TestCase):
    hdr: str
    cpp: str
    test_cpp: str
    ergo: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.hdr = TRAVERSAL_H.read_text(encoding="utf-8")
        cls.cpp = TRAVERSAL_CPP.read_text(encoding="utf-8")
        cls.test_cpp = TRAVERSAL_TEST_CPP.read_text(encoding="utf-8")
        cls.ergo = json.loads(ERGONOMIC_JSON.read_text(encoding="utf-8"))

    def test_1_files_exist_and_balanced_cpp_syntax(self) -> None:
        """All 3 C++ files exist, have clean include structure, and balanced braces/parens/brackets."""
        for path, text in ((TRAVERSAL_H, self.hdr), (TRAVERSAL_CPP, self.cpp), (TRAVERSAL_TEST_CPP, self.test_cpp)):
            self.assertGreater(len(text), 500, f"{path.name} unexpectedly short")
            stripped = strip_cpp_comments_and_strings(text)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced {{ }} in {path.name}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced ( ) in {path.name}")
            self.assertEqual(stripped.count("["), stripped.count("]"), f"Unbalanced [ ] in {path.name}")

        self.assertTrue(self.hdr.lstrip().startswith("#pragma once"))
        hdr_includes = re.findall(r'^#include\s+"([^"]+)"', self.hdr, re.M)
        self.assertGreaterEqual(len(hdr_includes), 3)
        self.assertEqual(hdr_includes[-1], "SpaceTraversalSystem.generated.h", "generated.h must be LAST #include")
        self.assertNotIn("SpaceAnimInstance.h", hdr_includes, "SpaceTraversalSystem.h must forward-declare ESpaceStance")
        self.assertIn("enum class ESpaceStance : uint8;", self.hdr)

        cpp_includes = re.findall(r'^#include\s+"([^"]+)"', self.cpp, re.M)
        self.assertGreaterEqual(len(cpp_includes), 4)
        self.assertEqual(cpp_includes[0], "SpaceTraversalSystem.h", "IWYU requires SpaceTraversalSystem.h as first include")

    def test_2_uht_and_clang20_hygiene(self) -> None:
        """All UENUM/USTRUCT macros satisfy UE 5.8 UHT & Clang 20 -Werror hygiene."""
        enums = re.findall(r"UENUM\([^\)]*\)\s*enum\s+class\s+(\w+)\s*:\s*(\w+)", self.hdr)
        self.assertGreaterEqual(len(enums), 5)
        for name, underlying in enums:
            self.assertEqual(underlying, "uint8", f"UENUM {name} must use : uint8")

        ustructs = re.findall(r"USTRUCT\([^\)]*\)\s*struct\s+(?:SPACEGAME_API\s+)?(\w+)\s*\{(.*?)\n\};", self.hdr, re.S)
        self.assertGreaterEqual(len(ustructs), 4)
        for name, body in ustructs:
            self.assertIn("GENERATED_BODY()", body, f"USTRUCT {name} missing GENERATED_BODY()")
            for prop in re.finditer(r"UPROPERTY\([^\)]*\)\s*([^\n;]+);", body):
                decl = prop.group(1)
                for forbidden in ("uint32", "size_t", "TFunction", "ESpaceStance"):
                    self.assertNotIn(forbidden, decl, f"UHT-unsafe UPROPERTY type `{forbidden}` in {name}: {decl}")

        for text in (self.hdr, self.cpp, self.test_cpp):
            self.assertNotIn("sizeof(", text, "Prefer UE_ARRAY_COUNT over raw sizeof()")

    def test_3_ergonomic_standards_and_api_contract(self) -> None:
        """Ergonomic constants align with ergonomic_standards.json and traversal bands."""
        ref = self.ergo["architectural_law"]["reference_character"]
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "ReferenceCharacterHeightCm"),
            ref["standing_height_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "StandingEyeHeightCm"),
            ref["standing_eye_z_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "StandingCapsuleHalfHeightCm"),
            ref["capsule_half_height_m"] * 100.0,
            places=2,
        )

        # Standardized traversal bands (cm)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StepUpMinHeightCm"), 30.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StepUpMaxHeightCm"), 55.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HurdleMinHeightCm"), 50.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HurdleMaxHeightCm"), 95.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HurdleMaxDepthCm"), 85.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "VaultMinHeightCm"), 85.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "VaultMaxHeightCm"), 130.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "VaultMaxDepthCm"), 115.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "BarricadeCanonicalHeightCm"), 105.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "MantleMinHeightCm"), 125.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "MantleMaxHeightCm"), 215.0, places=2)

        self.assertEqual(
            parse_cpp_enum(self.hdr, "ESpaceTraversalAction"),
            ["None", "StepUpLow", "HurdleLow", "VaultCover", "MantleMedium"],
        )

        for symbol in (
            "struct SPACEGAME_API FSpaceTraversalProbeResult",
            "struct SPACEGAME_API FSpaceTraversalClipSpec",
            "struct SPACEGAME_API FSpaceTraversalAnimSnapshot",
            "class SPACEGAME_API FSpaceTraversalProber",
            "class SPACEGAME_API FSpaceTraversalClipCatalog",
            "class SPACEGAME_API FSpaceTraversalController",
            "ObstacleHeightCm",
            "ObstacleDepthCm",
            "FrontLedgePoint",
            "BackLedgePoint",
            "LandingPoint",
            "WallNormal",
            "bClearLandingSpace",
            "SelectClip",
            "HandPlantWorldTargetCm",
            "WarpAlpha",
            "ActiveClipPath",
        ):
            self.assertIn(symbol, self.hdr, f"Missing required symbol `{symbol}` in SpaceTraversalSystem.h")

    def test_4_every_referenced_gasp_clip_exists_on_disk_and_all_44_cataloged(self) -> None:
        """EVERY /Game/Animation/MetaHuman/Retargeted/... path in C++ exists as a real .uasset on disk!"""
        cpp_paths = sorted(set(CLIP_PATH_RE.findall(self.cpp)))
        test_paths = sorted(set(CLIP_PATH_RE.findall(self.test_cpp)))
        all_referenced = sorted(set(cpp_paths) | set(test_paths))

        self.assertGreaterEqual(len(cpp_paths), 44, "Expected at least all 44 GASP traversal + jump clips in SpaceTraversalSystem.cpp")

        missing_on_disk: list[str] = []
        empty_on_disk: list[str] = []
        for ue_path in all_referenced:
            uasset = ue_path_to_uasset(ue_path)
            if not uasset.is_file():
                missing_on_disk.append(f"{ue_path} -> {uasset}")
            elif uasset.stat().st_size == 0:
                empty_on_disk.append(f"{ue_path} -> {uasset}")

        self.assertEqual(missing_on_disk, [], f"Clip paths missing on disk:\n" + "\n".join(missing_on_disk))
        self.assertEqual(empty_on_disk, [], f"Zero-byte .uasset files:\n" + "\n".join(empty_on_disk))

        # Verify 100% coverage of all 44 on-disk GASP traversal & unarmed jump clips in Locomotion/Jog/!
        on_disk_jog_clips = sorted(
            f"/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/{p.stem}"
            for p in JOG_RETARGETED_DIR.glob("*.uasset")
            if ("Traversal_" in p.stem or "_Jump_" in p.stem)
        )
        self.assertEqual(
            len(on_disk_jog_clips),
            44,
            f"Expected exact 44 traversal + unarmed jump .uassets on disk in {JOG_RETARGETED_DIR}, found {len(on_disk_jog_clips)}",
        )
        uncataloged = sorted(set(on_disk_jog_clips) - set(cpp_paths))
        self.assertEqual(uncataloged, [], f"On-disk GASP clips not cataloged in SpaceTraversalSystem.cpp:\n" + "\n".join(uncataloged))

        # Verify all 12 on-disk armed Pistol/Rifle jump clips in Combat/Rifle/ are also cataloged!
        on_disk_armed_jumps = sorted(
            f"/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/{p.stem}"
            for p in RIFLE_RETARGETED_DIR.glob("*.uasset")
            if "_Jump_" in p.stem
        )
        self.assertEqual(len(on_disk_armed_jumps), 12)
        uncataloged_armed = sorted(set(on_disk_armed_jumps) - set(cpp_paths))
        self.assertEqual(uncataloged_armed, [], f"Uncataloged armed jump clips:\n" + "\n".join(uncataloged_armed))

    def test_5_clang_werror_compile_and_execute_automation_suite(self) -> None:
        """Compiles actual SpaceTraversalSystem.cpp + SpaceTraversalSystemTest.cpp under clang++ -Werror and runs all tests!"""
        clang = shutil.which("clang++")
        self.assertIsNotNone(clang, "clang++ must be available to run -Werror compile verification")
        assert clang is not None

        with tempfile.TemporaryDirectory(prefix="space_traversal_clang_") as tmpdir_str:
            tmp = Path(tmpdir_str)
            (tmp / "CoreMinimal.h").write_text(UE_SHIM_HEADER, encoding="utf-8")
            (tmp / "Templates").mkdir()
            (tmp / "Templates" / "Function.h").write_text('#pragma once\n#include "CoreMinimal.h"\n', encoding="utf-8")
            (tmp / "Misc").mkdir()
            (tmp / "Misc" / "AutomationTest.h").write_text(AUTOMATION_SHIM_HEADER, encoding="utf-8")
            (tmp / "Engine").mkdir()
            (tmp / "Engine" / "World.h").write_text('#pragma once\n#include "CoreMinimal.h"\n', encoding="utf-8")
            (tmp / "GameFramework").mkdir()
            (tmp / "GameFramework" / "Actor.h").write_text('#pragma once\n#include "CoreMinimal.h"\n', encoding="utf-8")
            (tmp / "CollisionQueryParams.h").write_text('#pragma once\n#include "CoreMinimal.h"\n', encoding="utf-8")
            (tmp / "SpaceTraversalSystem.generated.h").write_text("#pragma once\n", encoding="utf-8")
            (tmp / "SpaceAnimInstance.h").write_text(MOCK_ANIM_INSTANCE_HEADER, encoding="utf-8")
            main_cpp = tmp / "main.cpp"
            main_cpp.write_text(RUNNER_MAIN_CPP, encoding="utf-8")
            out_bin = tmp / "space_traversal_test_bin"

            cmd = [
                clang,
                "-std=c++20",
                "-DWITH_DEV_AUTOMATION_TESTS=1",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Wshadow",
                "-Wswitch",
                "-Wunused-parameter",
                "-Wunused-variable",
                "-Wsign-conversion",
                f"-I{tmp}",
                f"-I{REPO_ROOT / 'Source' / 'SpaceGame' / 'Public'}",
                str(TRAVERSAL_CPP),
                str(TRAVERSAL_TEST_CPP),
                str(main_cpp),
                "-o",
                str(out_bin),
            ]
            compile_res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertEqual(
                compile_res.returncode,
                0,
                f"clang++ -Werror compile failed!\nSTDOUT:\n{compile_res.stdout}\nSTDERR:\n{compile_res.stderr}",
            )

            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, check=False)
            self.assertEqual(
                run_res.returncode,
                0,
                f"SpaceTraversalSystemTest execution failed!\nSTDOUT:\n{run_res.stdout}\nSTDERR:\n{run_res.stderr}",
            )
            self.assertIn("FAILURES=0 OK=1", run_res.stdout)
            m = re.search(r"CHECKS=(\d+)", run_res.stdout)
            self.assertIsNotNone(m)
            assert m is not None
            self.assertGreaterEqual(int(m.group(1)), 50, "Expected >= 50 live C++ assertions executed")


if __name__ == "__main__":
    unittest.main()
