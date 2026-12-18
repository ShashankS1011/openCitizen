#!/usr/bin/env python3
"""Division-Style Tactical Cover & Squad Movement System Verification Suite.

`Tools/tests/test_division_cover_system.py`

Validates:
  1. Static C++ / UHT hygiene & Clang 20 `-Werror` compliance across:
       - `Source/SpaceGame/Public/SpaceCoverSystem.h`
       - `Source/SpaceGame/Private/SpaceCoverSystem.cpp`
       - `Source/SpaceGame/Private/Tests/SpaceCoverSystemTest.cpp`
  2. 100% ergonomic alignment with:
       - `Content/Animation/SmartObjects/ergonomic_standards.json`
       - `Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json`
  3. Complete Division tactical cover API contract:
       - `ESpaceCoverHeight` (None, Low, High)
       - `ESpaceCoverState` (all 11 states)
       - `ESpaceCoverFacing` (LeftShoulder, RightShoulder)
       - `FSpaceCoverEdge`, `FSpaceCoverSlot`, `FSpaceCoverAnimSnapshot`, `FSpaceCoverSmartPropDescriptor`
       - `FSpaceCoverQuery`, `FSpaceDivisionCoverController`, `USpaceCoverSubsystem`
       - Tier-3 `mkh_deployable_cover_barricade` descriptor & `FSpaceSmartObjectRegistry` import
       - Zero circular header inclusion (`SpaceCoverSystem.h` forward-declares `ESpaceStance`)
  4. Native Clang++ `-std=c++20 -Wall -Wextra -Werror -Wshadow -Wswitch` compilation AND live
     execution of `SpaceCoverSystem.cpp` + `SpaceCoverSystemTest.cpp` against minimal UE 5.8 shims!

Usage:
    python3 Tools/tests/test_division_cover_system.py -v
    python3 -m unittest Tools/tests/test_division_cover_system.py -v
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
COVER_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceCoverSystem.h"
COVER_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCoverSystem.cpp"
COVER_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceCoverSystemTest.cpp"
ERGONOMIC_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
COMBAT_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"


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


UE_SHIM_HEADER = r"""#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <map>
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
	template <typename T>
	T Sign(T V) { return (V > T(0)) ? T(1) : ((V < T(0)) ? T(-1) : T(0)); }
	template <typename T, typename U>
	T Lerp(const T& A, const T& B, U Alpha) { return A + (B - A) * Alpha; }
	inline int32 FloorToInt(float V) { return static_cast<int32>(std::floor(V)); }
	inline double Cos(double V) { return std::cos(V); }
	inline double Sin(double V) { return std::sin(V); }
	inline double Acos(double V) { return std::acos(V); }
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

struct FRotator
{
	double Pitch = 0.0;
	double Yaw = 0.0;
	double Roll = 0.0;
	static const FRotator ZeroRotator;
	FRotator() = default;
	FRotator(double InPitch, double InYaw, double InRoll) : Pitch(InPitch), Yaw(InYaw), Roll(InRoll) {}
};
inline const FRotator FRotator::ZeroRotator(0.0, 0.0, 0.0);

struct FTransform
{
	FRotator Rot;
	FVector Translation;
	FTransform() = default;
	FTransform(const FRotator& InRot, const FVector& InTrans) : Rot(InRot), Translation(InTrans) {}
	FVector TransformPosition(const FVector& LocalPos) const { return Translation + LocalPos; }
	FVector TransformVectorNoScale(const FVector& LocalVec) const { return LocalVec; }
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

template <typename K, typename V>
struct TPair
{
	K Key;
	V Value;
};

template <typename K, typename V>
class TMap
{
public:
	std::vector<TPair<K, V>> Entries;

	void Reset() { Entries.clear(); }
	int32 Num() const { return static_cast<int32>(Entries.size()); }
	bool Contains(const K& Key) const { return Find(Key) != nullptr; }
	V& Add(const K& Key, const V& Val)
	{
		if (V* Existing = Find(Key))
		{
			*Existing = Val;
			return *Existing;
		}
		Entries.push_back(TPair<K, V>{Key, Val});
		return Entries.back().Value;
	}
	V& FindOrAdd(const K& Key)
	{
		if (V* Existing = Find(Key))
		{
			return *Existing;
		}
		Entries.push_back(TPair<K, V>{Key, V{}});
		return Entries.back().Value;
	}
	V* Find(const K& Key)
	{
		for (TPair<K, V>& E : Entries)
		{
			if (E.Key == Key)
			{
				return &E.Value;
			}
		}
		return nullptr;
	}
	const V* Find(const K& Key) const
	{
		for (const TPair<K, V>& E : Entries)
		{
			if (E.Key == Key)
			{
				return &E.Value;
			}
		}
		return nullptr;
	}
	void Remove(const K& Key)
	{
		Entries.erase(
			std::remove_if(Entries.begin(), Entries.end(), [&](const TPair<K, V>& E) { return E.Key == Key; }),
			Entries.end());
	}
	auto begin() { return Entries.begin(); }
	auto end() { return Entries.end(); }
	auto begin() const { return Entries.begin(); }
	auto end() const { return Entries.end(); }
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

struct FSubsystemCollectionBase {};

class UWorldSubsystem
{
public:
	using Super = UWorldSubsystem;
	virtual ~UWorldSubsystem() = default;
	virtual void Initialize(FSubsystemCollectionBase& /*Collection*/) {}
	virtual void Deinitialize() {}
	UWorld* GetWorld() const { return nullptr; }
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
	extern "C" int RunSpaceCoverAutomationTest() \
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

MOCK_SMART_OBJECT_HEADER = r"""#pragma once
#include "CoreMinimal.h"

struct FSpaceSmartObjectSlotDef
{
	float EffectiveCoverHeightM = 0.0f;
	FVector FacingLocal = FVector::ForwardVector;
	bool bAllowPopupFire = false;
	bool bAllowLeftPeek = false;
	bool bAllowRightPeek = false;
};

struct FSpacePropInteractionDef
{
	FString PartId;
	FString Family;
	FVector BoundsMinM = FVector::ZeroVector;
	FVector BoundsMaxM = FVector::ZeroVector;
	TArray<FSpaceSmartObjectSlotDef> Slots;
};

class FSpaceSmartObjectRegistry
{
public:
	const FSpacePropInteractionDef* FindCoverPropDef(const FString& /*PropKindOrAsset*/) const { return nullptr; }
};
"""

RUNNER_MAIN_CPP = r"""extern "C" int RunSpaceCoverAutomationTest();
int main()
{
	return RunSpaceCoverAutomationTest();
}
"""


class TestDivisionCoverSystem(unittest.TestCase):
    hdr: str
    cpp: str
    test_cpp: str
    ergo: dict
    combat: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.hdr = COVER_H.read_text(encoding="utf-8")
        cls.cpp = COVER_CPP.read_text(encoding="utf-8")
        cls.test_cpp = COVER_TEST_CPP.read_text(encoding="utf-8")
        cls.ergo = json.loads(ERGONOMIC_JSON.read_text(encoding="utf-8"))
        cls.combat = json.loads(COMBAT_JSON.read_text(encoding="utf-8"))

    def test_1_files_exist_and_balanced_cpp_syntax(self) -> None:
        """All 3 C++ files exist, have clean include structure, and balanced braces/parens/brackets."""
        for path, text in ((COVER_H, self.hdr), (COVER_CPP, self.cpp), (COVER_TEST_CPP, self.test_cpp)):
            self.assertGreater(len(text), 500, f"{path.name} unexpectedly short")
            stripped = strip_cpp_comments_and_strings(text)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced {{ }} in {path.name}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced ( ) in {path.name}")
            self.assertEqual(stripped.count("["), stripped.count("]"), f"Unbalanced [ ] in {path.name}")

        # Header pragma once, UHT generated.h last include, and zero circular SpaceAnimInstance.h include.
        self.assertTrue(self.hdr.lstrip().startswith("#pragma once"))
        hdr_includes = re.findall(r'^#include\s+"([^"]+)"', self.hdr, re.M)
        self.assertGreaterEqual(len(hdr_includes), 3)
        self.assertEqual(hdr_includes[-1], "SpaceCoverSystem.generated.h", "generated.h must be the LAST #include")
        self.assertNotIn("SpaceAnimInstance.h", hdr_includes, "SpaceCoverSystem.h must forward-declare ESpaceStance (no circular include)")
        self.assertIn("enum class ESpaceStance : uint8;", self.hdr)

        # IWYU: SpaceCoverSystem.cpp must include SpaceCoverSystem.h FIRST.
        cpp_includes = re.findall(r'^#include\s+"([^"]+)"', self.cpp, re.M)
        self.assertGreaterEqual(len(cpp_includes), 4)
        self.assertEqual(cpp_includes[0], "SpaceCoverSystem.h", "IWYU requires SpaceCoverSystem.h as first include in .cpp")
        self.assertIn("SpaceAnimInstance.h", cpp_includes)
        self.assertIn("SpaceSmartObjectRegistry.h", cpp_includes)

    def test_2_uht_and_clang20_hygiene(self) -> None:
        """All UENUM/USTRUCT/UCLASS macros and virtual overrides satisfy UE 5.8 UHT & Clang 20 -Werror."""
        # Every UENUM uses uint8 underlying type.
        for m in re.finditer(r"UENUM\([^\)]*\)\s*enum\s+class\s+(\w+)\s*:\s*(\w+)", self.hdr):
            self.assertEqual(m.group(2), "uint8", f"UENUM {m.group(1)} must use : uint8")

        # Every USTRUCT and UCLASS has GENERATED_BODY().
        ustructs = re.findall(r"USTRUCT\([^\)]*\)\s*struct\s+(?:SPACEGAME_API\s+)?(\w+)\s*\{(.*?)\n\};", self.hdr, re.S)
        self.assertGreaterEqual(len(ustructs), 5)
        for name, body in ustructs:
            self.assertIn("GENERATED_BODY()", body, f"USTRUCT {name} missing GENERATED_BODY()")
            # No unsupported UPROPERTY types (uint32, size_t, TFunction, ESpaceStance).
            for prop in re.finditer(r"UPROPERTY\([^\)]*\)\s*([^\n;]+);", body):
                decl = prop.group(1)
                for forbidden in ("uint32", "size_t", "TFunction", "ESpaceStance"):
                    self.assertNotIn(forbidden, decl, f"UHT-unsafe UPROPERTY type `{forbidden}` in {name}: {decl}")

        self.assertRegex(self.hdr, r"UCLASS\([^\)]*\)\s*class\s+SPACEGAME_API\s+USpaceCoverSubsystem\s*:\s*public\s+UWorldSubsystem")
        self.assertIn("virtual void Initialize(FSubsystemCollectionBase& Collection) override;", self.hdr)
        self.assertIn("virtual void Deinitialize() override;", self.hdr)

        # No raw C-array sizeof division.
        for text in (self.hdr, self.cpp, self.test_cpp):
            self.assertNotIn("sizeof(", text, "Prefer UE_ARRAY_COUNT over raw sizeof()")

    def test_3_ergonomic_standards_alignment(self) -> None:
        """Every cover height, standoff, crouch, peek, and speed constant matches canonical JSON specs."""
        ref = self.ergo["architectural_law"]["reference_character"]
        low_cfg = self.combat["armed_and_prop_stances"]["CombatCoverLow"]
        high_cfg = self.combat["armed_and_prop_stances"]["CombatCoverHigh"]
        low_geo = low_cfg["cover_geometry_contract"]
        high_geo = high_cfg["cover_geometry_contract"]
        rules = self.combat["tactical_cover_prop_classifier"]["classification_rules"]
        civ_speeds = self.combat["speed_hierarchy_contracts"]["reference_civilian_speeds_cm_per_sec"]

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
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "LowCoverCapsuleHalfHeightCm"),
            low_geo["crouch_capsule_half_height_cm"],
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "LowCoverPelvisDropCm"),
            high_geo["stand_capsule_half_height_cm"] - low_geo["crouch_capsule_half_height_cm"],
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CoverBackOffsetCm"),
            rules["agent_standoff_from_face_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "LowCoverMinHeightCm"),
            rules["low_cover_effective_height_range_m"][0] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "LowCoverMaxHeightCm"),
            rules["low_cover_effective_height_range_m"][1] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandardLowCoverMinCm"), 95.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandardLowCoverMaxCm"), 115.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HighCoverMinHeightCm"), 155.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandardHighCoverMinCm"), 165.0, places=2)
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "LowCoverPopUpOffsetCm"),
            low_geo["popup_vertical_clearance_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CornerPeekLateralOffsetCm"),
            low_geo["side_lean_lateral_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CornerPeekForwardOffsetCm"),
            high_geo["corner_peek_forward_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "MinCoverWidthCm"),
            rules["min_cover_width_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CoverMoveLowSpeedCm"),
            low_cfg["max_speed_cm_per_sec"],
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CoverMoveHighSpeedCm"),
            high_cfg["max_speed_cm_per_sec"],
            places=2,
        )
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "CoverToCoverDashSpeedCm"),
            civ_speeds["Jog"],
            places=2,
        )
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "ConcealmentDotMin"), 0.45, places=3)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "FlankedDotThreshold"), 0.15, places=3)

    def test_4_division_api_contract(self) -> None:
        """All required enums, structs, subsystem methods, barricade preset, and tests are present."""
        self.assertEqual(
            parse_cpp_enum(self.hdr, "ESpaceCoverHeight"),
            ["None", "Low", "High"],
        )
        self.assertEqual(
            parse_cpp_enum(self.hdr, "ESpaceCoverState"),
            [
                "Exposed",
                "ApproachingCover",
                "CoverIdle",
                "CoverMoveAlongEdge",
                "CoverPeekOverTop",
                "CoverPeekLeftCorner",
                "CoverPeekRightCorner",
                "CoverBlindFire",
                "CoverReloading",
                "CoverToCoverDash",
                "VaultingOverLowCover",
            ],
        )
        self.assertEqual(
            parse_cpp_enum(self.hdr, "ESpaceCoverFacing"),
            ["LeftShoulder", "RightShoulder"],
        )

        for required_symbol in (
            "struct SPACEGAME_API FSpaceCoverEdge",
            "struct SPACEGAME_API FSpaceCoverSlot",
            "struct SPACEGAME_API FSpaceCoverSmartPropDescriptor",
            "struct SPACEGAME_API FSpaceCoverScoreBreakdown",
            "struct SPACEGAME_API FSpaceCoverAnimSnapshot",
            "struct SPACEGAME_API FSpaceCoverQueryParams",
            "class SPACEGAME_API FSpaceCoverQuery",
            "class SPACEGAME_API FSpaceDivisionCoverController",
            "class SPACEGAME_API USpaceCoverSubsystem",
            "bHasLeftCorner",
            "bHasRightCorner",
            "OccupantId",
            "WallNormalWorld",
            "FacingShoulder",
            "PeekAlpha",
            "CrouchAlpha",
            "DashSpeedCmPerSec",
            "BackOffsetCm",
            "ProbeWorldCoverAround",
            "IsDashPathClearInWorld",
            "RegisterSmartObjectProp",
            "ImportFromSmartObjectRegistry",
            "ScoreCoverSlot",
            "FindBestCover",
            "FindAdjacentCoverForDash",
            "ClaimSlot",
            "ReleaseSlot",
            "MakeDeployableBarricadeDescriptor",
        ):
            self.assertIn(required_symbol, self.hdr, f"Missing API symbol `{required_symbol}` in SpaceCoverSystem.h")

        self.assertIn("mkh_deployable_cover_barricade", self.cpp)
        self.assertIn("IMPLEMENT_SIMPLE_AUTOMATION_TEST", self.test_cpp)
        self.assertIn("SpaceGame.Combat.DivisionCoverSystem", self.test_cpp)

    def test_5_clang_werror_compile_and_execute_automation_suite(self) -> None:
        """Compiles actual SpaceCoverSystem.cpp + SpaceCoverSystemTest.cpp under clang++ -Werror -Wshadow and runs all tests!"""
        clang = shutil.which("clang++")
        self.assertIsNotNone(clang, "clang++ must be available to run -Werror compile verification")
        assert clang is not None

        with tempfile.TemporaryDirectory(prefix="space_cover_clang_") as tmpdir_str:
            tmp = Path(tmpdir_str)
            # Minimal UE 5.8 shim headers matching exact include paths used by SpaceCoverSystem.{h,cpp} & Test.cpp
            (tmp / "CoreMinimal.h").write_text(UE_SHIM_HEADER, encoding="utf-8")
            (tmp / "Subsystems").mkdir()
            (tmp / "Subsystems" / "WorldSubsystem.h").write_text("#pragma once\n#include \"CoreMinimal.h\"\n", encoding="utf-8")
            (tmp / "Templates").mkdir()
            (tmp / "Templates" / "Function.h").write_text("#pragma once\n#include \"CoreMinimal.h\"\n", encoding="utf-8")
            (tmp / "Misc").mkdir()
            (tmp / "Misc" / "AutomationTest.h").write_text(AUTOMATION_SHIM_HEADER, encoding="utf-8")
            (tmp / "Engine").mkdir()
            (tmp / "Engine" / "World.h").write_text("#pragma once\n#include \"CoreMinimal.h\"\n", encoding="utf-8")
            (tmp / "GameFramework").mkdir()
            (tmp / "GameFramework" / "Actor.h").write_text("#pragma once\n#include \"CoreMinimal.h\"\n", encoding="utf-8")
            (tmp / "CollisionQueryParams.h").write_text("#pragma once\n#include \"CoreMinimal.h\"\n", encoding="utf-8")
            (tmp / "SpaceCoverSystem.generated.h").write_text("#pragma once\n", encoding="utf-8")
            (tmp / "SpaceAnimInstance.h").write_text(MOCK_ANIM_INSTANCE_HEADER, encoding="utf-8")
            (tmp / "SpaceSmartObjectRegistry.h").write_text(MOCK_SMART_OBJECT_HEADER, encoding="utf-8")
            main_cpp = tmp / "main.cpp"
            main_cpp.write_text(RUNNER_MAIN_CPP, encoding="utf-8")
            out_bin = tmp / "space_cover_test_bin"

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
                str(COVER_CPP),
                str(COVER_TEST_CPP),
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
                f"SpaceCoverSystemTest execution failed!\nSTDOUT:\n{run_res.stdout}\nSTDERR:\n{run_res.stderr}",
            )
            self.assertIn("FAILURES=0 OK=1", run_res.stdout)
            m = re.search(r"CHECKS=(\d+)", run_res.stdout)
            self.assertIsNotNone(m)
            assert m is not None
            self.assertGreaterEqual(int(m.group(1)), 50, "Expected >= 50 live C++ assertions executed")


if __name__ == "__main__":
    unittest.main()
