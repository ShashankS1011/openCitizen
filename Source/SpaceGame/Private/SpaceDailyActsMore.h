// (No guard: this is part of SpaceDailyActs.h, inside SpaceDaily::Acts, after the holds and places it shares.)
// More acts: trades at work, people with one another, idling that is not standing, and what they do about the player.

		// ------------------------------------------------------------------ trades, before a wall or a machine
		// The grinder lies across the wall, its disc to the left, the other hand on its head.
		static const FHand GrindAt{EFrame::Work, {-6.,-1.,2.}, {-.10,.20,.97}, {.10,.98,-.20}, .84, EPoint::Tip, {.84,-.30,-.46}};
		static const FHand GrindLow{EFrame::Work, {-2.,-1.,-19.}, {-.25,.25,.93}, {.05,.97,-.26}, .84, EPoint::Tip, {.84,-.34,-.42}};
		static const FHand OnHead = H(EFrame::Other, {15.,-1.,-5.}, {-.42,-.90,.10}, {.05,.10,.99}, .60, {-.80,-.34,-.50});
		static const FHand GrindHung = H(EFrame::Hip, {22.,9.,-6.}, {-.05,.62,-.78}, {-1.,0.,0.}, .86, {.3,-.95,0.});
		static const FStep PanelGrind[] = {
			S(OnHead, GrindAt, {.17,-.06,.35,.10,-.10,-.12,.05}, .95, 4., 8., EDo::Grind),
			S(OnHead, GrindLow, {.22,.02,-.40,.16,-.06,.10,.16}, .9, 3.5, 7., EDo::Grind),
			S(M(H(EFrame::Work, {9.,-2.2,3.}, {-.35,.30,.88}, {-.20,.96,-.10}, .22)), GrindHung, {.16,-.05,.40,.04,-.08}, .8, 1.4, 2.8, EDo::Brush, 0, .8, EWhen::Any, true),
			S(M(OnHip), GrindHung, {-.04,.02,-.55,-.06,.20}, .9, 1.8, 3.6, EDo::Still, 0, .7),
		};
		// A dark glass on a handle before the face, down while they look at the seam with their own eyes.
		static const FHand ShieldUp{EFrame::Mouth, {-2.,15.5,-15.}, {.10,.99,.06}, {.99,-.10,0.}, .86, EPoint::Palm, {-.62,-.20,-.76}};
		static const FHand ShieldDown{EFrame::Chest, {-17.,24.,-36.}, {.10,.80,-.58}, {.98,-.10,.05}, .86, EPoint::Palm, {-.72,-.40,-.56}};
		static const FHand TorchAt = Tip(EFrame::Work, {7.,-1.,-8.}, {-.42,.86,-.24}, {-.86,-.48,-.10}, .84, {.76,-.36,-.54});
		static const FHand TorchBack = H(EFrame::Chest, {18.,25.,-32.}, {-.25,.92,-.10}, {-.95,-.25,0.}, .84, {.70,-.40,-.58});
		static const FStep PanelShield[] = {
			S(ShieldUp, TorchAt, {.16,-.03,.20,.10,.06,.05,.10}, .9, 4.5, 10., EDo::Weld),
			S(ShieldDown, TorchBack, {.21,-.05,-.35,.12,-.05,-.08,.10}, .7, 1.6, 3.2),
			S(ShieldUp, Tip(EFrame::Work, {-5.,-1.,2.}, {-.42,.86,-.24}, {-.86,-.48,-.10}, .84, {.76,-.36,-.54}), {.13,-.10,.45,.03,-.03,-.06}, .9, 4., 8., EDo::Weld),
			S(ShieldDown, TorchBack, {-.05,.02,-.60,-.08,.16}, .9, 1.6, 3.4, EDo::Still, 0, .6),
		};
		// A bolt that will not come: both hands on the wrench and the whole weight behind it.
		static const FHand HeaveAt = Tip(EFrame::Work, {-9.,-2.,-13.}, {-.62,.70,-.10}, {-.62,-.50,-.60}, .90, {.76,-.50,-.42});
		static const FHand OnWrench = H(EFrame::Other, {-10.5,.5,1.8}, {-.10,.98,-.10}, {.05,.10,-.99}, .82, {-.76,-.44,-.46});
		static const FHand WrenchHung = H(EFrame::Hip, {21.,8.,-8.}, {-.10,.60,-.78}, {-1.,0.,0.}, .88, {.3,-.95,0.});
		static const FStep PanelHeave[] = {
			S(OnWrench, HeaveAt, {.20,-.08,.10,.12,.05,.0,.22}, .95, 4.2, 8.4, EDo::Heave),
			S(M(Brace), HeaveAt, {.17,-.04,.40,.10,.0,.0,.10}, .85, 3.4, 5.6, EDo::Ratchet),
			S(M(OnHip), WrenchHung, {-.06,.0,-.60,-.10,.10}, .9, 1.8, 3.4, EDo::Still, 0, .8),
			S(Free, WrenchHung, {.05,-.03,.50,.14,-.12}, .8, 1.4, 2.6),
		};
		static const FStep PanelPaint[] = {
			S(Free, Tip(EFrame::Work, {7.,-2.6,14.}, {-.20,.55,.81}, {-.72,.48,-.50}, .84, {.84,-.24,-.48}), {.06,.05,.45,-.12,.06}, .9, 5., 10., EDo::Paint),
			S(M(OnHip), Tip(EFrame::Work, {-9.,-2.6,4.}, {-.40,.66,.64}, {-.66,.40,-.64}, .84, {.80,-.30,-.52}), {.10,-.08,-.35,.02,-.10}, .9, 4., 8., EDo::Paint),
			S(M(Pocket), Tip(EFrame::Work, {10.,-2.6,-24.}, {-.20,.80,-.10}, {-.80,.10,-.60}, .84, {.84,-.36,-.40}), {.16,.03,.20,.18,.05,.0,.34}, 1., 4., 8., EDo::Paint),
			S(M(OnHip), H(EFrame::Chest, {21.,24.,-30.}, {-.10,.86,.30}, {-.95,-.10,0.}, .84, {.70,-.50,-.50}), {-.07,.04,-.60,-.10,.10,.10}, .9, 2., 4.4),
		};
		static const FHand BuffAt = H(EFrame::Work, {6.,-2.2,6.}, {-.40,.10,.91}, {0.,1.,-.05}, .12, {.80,-.36,-.46});
		static const FStep PanelBuff[] = { // both palms on one cloth, round and round, their weight on it
			S(H(EFrame::Work, {-3.,-3.6,1.}, {.55,.08,.83}, {0.,1.,-.05}, .12, {-.80,-.36,-.46}), BuffAt, {.21,.0,.10,.02,.0,.0,.10}, .9, 4., 8., EDo::Buff),
			S(M(Brace), H(EFrame::Work, {15.,-2.2,-16.}, {-.30,.10,.95}, {0.,1.,-.05}, .12, {.80,-.36,-.46}), {.23,.05,-.40,.18,.08,.0,.24}, .9, 3., 6., EDo::Buff),
			S(Free, H(EFrame::Chest, {12.,26.,-30.}, {-.60,.72,-.20}, {-.40,-.20,-.88}, .4), {.15,-.10,.55,.0,-.20,-.24,.12}, .9, 1.6, 3.),
		};

		// ------------------------------------------------------------------ with a hose, a mop, a list
		static const FHand CoilHeld = H(EFrame::Chest, {-15.,27.,-22.}, {.42,.66,-.62}, {.62,-.66,-.30}, .74, {-.80,-.30,-.52});
		static const FStep HoseCoil[] = {
			S(CoilHeld, H(EFrame::Chest, {2.,30.,-24.}, {-.62,.70,-.34}, {-.55,-.40,-.72}, .66, {.80,-.34,-.50}), {.05,.02,.35,.16,-.03}, .9, 5., 11., EDo::Coil),
			S(CoilHeld, H(EFrame::Chest, {2.,30.,-27.}, {-.62,.70,-.34}, {-.55,-.40,-.72}, .66, {.80,-.34,-.50}), {.16,.10,-.40,.18,.12,.0,.16}, .9, 4., 8., EDo::Coil),
			S(CoilHeld, H(EFrame::Chest, {-5.,30.,-30.}, {-.80,.52,-.30}, {-.40,-.60,-.69}, .50, {.80,-.34,-.50}), {.02,.0,.50,.22,-.12}, .8, 1.2, 2.2, EDo::Fit),
			S(CoilHeld, OnHip, {-.05,.02,-.60,-.05,.24}, .9, 1.6, 3.2, EDo::Still, 0, .6),
		};
		static const FStep Mop[] = {
			S(BroomLow, BroomTop, {.15,.0,.20,.18,.0,.0,.10}, 1., 5., 10., EDo::Mop),
			S(BroomLow, Thing(EFrame::Hip, {4.,60.5,-90.}, {.98,.17,0.}, {.03,-.31,.95}, .86, {.97,-.05,-.24}), {.13,.12,.45,.16,.08,.0,.10}, .9, 4., 8., EDo::Mop),
			S(Free, Thing(EFrame::Hip, {22.,24.,-90.}, {.98,.17,0.}, {-.02,-.05,1.}, .86, {.70,-.60,-.30}), {-.03,.02,.60,-.06,-.30}, 1., 2.5, 5.),
		};
		// Along a row of crates with a pad: a tap, a look, a finger for the next.
		static const FStep TallyWalk[] = {
			// (The finger goes along the row, the count is put down, and the arm swings again until the next few.)
			S(PadLow, Pointed(H(EFrame::Chest, {24.,39.,-7.}, {.40,.91,-.02}, {-.12,.05,-.99}, .64, {.76,-.42,-.50})), {.02,.12,.40,.02,.44}, .7, 2.4, 3.4, EDo::Tally),
			S(PadUp, PadTap, {.03,-.02,-.30,.28,-.06}, .7, .9, 1.7, EDo::Tap),
			S(PadLow, Free, {-.01,.02,-.30,-.02,.16}, .8, 3., 5.5),
			S(PadLow, Free, {-.01,.06,.30,-.03,.46}, .8, 1.2, 2.4),
		};

		// ------------------------------------------------------------------ in a kitchen
		static const FHand PanOn = Thing(EFrame::Work, {-5.,8.,5.8}, {.52,.85,0.}, {0.,0.,1.}, .84, {-.80,-.46,-.40});
		static const FStep CookPan[] = {
			S(PanOn, Tip(EFrame::Work, {-2.,6.,8.}, {-.62,.55,-.56}, {-.55,-.62,-.56}, .84, {.82,-.36,-.44}), {.10,.02,.35,.26,-.06}, .85, 3.5, 7., EDo::Stir),
			S(Thing(EFrame::Work, {-5.,5.,13.}, {.50,.86,.08}, {0.,-.08,1.}, .84, {-.80,-.46,-.40}), H(EFrame::Chest, {17.,25.,-29.}, {-.40,.86,.10}, {-.90,-.30,-.20}, .84), {.03,-.03,-.30,.20,-.08}, .8, 1.8, 2.8, EDo::Toss, 0, .8, EWhen::Any, true),
			S(PanOn, Tip(EFrame::Mouth, {0.,1.,-.4}, {-.76,.30,.56}, {-.42,-.88,-.10}, .84, {.70,.10,-.70}), {.04,.0,.25,.08,.0}, .95, .5, .9, EDo::Still, 0, .45),
			S(PanOn, H(EFrame::Chest, {18.,27.,-28.}, {-.40,.86,.10}, {-.90,-.30,-.20}, .84), {-.02,.02,-.50,-.05,.34}, .8, 1.6, 3.4),
		};
		static const FHand Claw = H(EFrame::Work, {-9.,2.,7.4}, {.66,.40,-.64}, {.30,-.48,-.82}, .62, {-.84,-.40,-.36});
		static const FHand KnifeAt = Tip(EFrame::Work, {.5,5.,5.2}, {-.30,.90,-.30}, {-.95,-.30,.05}, .88, {.80,-.44,-.42});
		static const FStep Chop[] = {
			S(Claw, KnifeAt, {.15,-.03,.25,.26,-.04}, .8, 3., 6.5, EDo::Chop),
			S(M(Flat), Tip(EFrame::Work, {7.,8.,4.6}, {-.50,.84,-.20}, {-.86,-.50,.0}, .88, {.80,-.44,-.42}), {.17,.05,.40,.24,.06}, .7, .9, 1.6, EDo::Wipe, 0, .7),
			S(Claw, KnifeAt, {.13,.02,-.35,.24,-.02}, .8, 3., 6., EDo::Chop),
			S(Claw, H(EFrame::Work, {17.,-6.,8.}, {-.30,.94,-.14}, {-.95,-.30,.0}, .88, {.80,-.44,-.42}), {.02,.02,-.50,-.02,.30}, .8, 1.4, 3.),
		};
		// A breath on the glass, round the rim with the cloth, up to the light, and back in its row.
		static const FHand GlassRow = Thing(EFrame::Rest, {0.,0.,0.}, {.87,-.50,0.}, {0.,0.,1.}, .5);
		static const FHand GlassShine = Thing(EFrame::Chest, {-7.,28.,-22.}, {.80,-.60,0.}, {.22,.10,.97}, .52, {-.78,-.12,-.60});
		static const FHand ClothLow = H(EFrame::Chest, {12.,26.,-30.}, {-.70,.60,-.30}, {-.40,-.20,-.88}, .4);
		static const FStep PolishRow[] = {
			S(GlassRow, ClothLow, {.12,-.06,-.40,.14,-.14}, .8, .3, .5, EDo::Still, TakeL),
			S(Thing(EFrame::Mouth, {-2.5,9.,-15.}, {.80,-.60,0.}, {.10,-.40,.91}, .52, {-.70,-.10,-.70}), ClothLow, {.05,.0,.20,.10,.0}, .8, .7, 1.1),
			S(GlassShine, H(EFrame::Other, {2.,-5.5,16.}, {-.35,.62,-.70}, {-.25,.70,.66}, .45, {.80,-.26,-.54}), {.04,.0,.35,.26,-.06}, .75, 3., 5.6, EDo::Polish),
			S(Thing(EFrame::Chest, {-11.,33.,-1.}, {.80,-.60,0.}, {.10,.30,.95}, .52, {-.78,-.12,-.60}), ClothLow, {-.04,-.03,-.40,-.14,-.14}, .8, 1.2, 2.2),
			S(GlassRow, ClothLow, {.13,-.06,-.40,.14,-.14}, .85, .3, .5, EDo::Still, PutL),
			S(Free, H(EFrame::Work, {12.,-2.,2.6}, {-.30,.95,-.08}, {-.10,-.08,-1.}, .16), {.10,.03,.45,.14,.08}, .8, 1.6, 3., EDo::Wipe, 0, .6),
		};
		// Goods up from under the counter, one from each side, and squared up in their row.
		static const FHand Under = H(EFrame::Work, {17.,-15.,-37.}, {-.12,.52,-.85}, {-.95,-.10,.05}, .50, {.80,-.56,-.20});
		static const FStep ShelfSort[] = {
			S(M(Flat), Under, {.24,.05,.30,.30,.10,.0,.42}, 1.1, .4, .8, EDo::Still, GetR),
			S(M(Flat), OnRest, {.13,.03,.35,.18,.06,.0,.03}, 1., .3, .5, EDo::Still, PutR),
			S(M(Under), Flat, {.24,-.05,-.30,.30,-.10,.0,.42}, 1.1, .4, .8, EDo::Still, GetL, 1., EWhen::Any, true),
			S(GlassRow, Flat, {.13,-.03,-.35,.18,-.06,.0,.03}, 1., .3, .5, EDo::Still, PutL, 1., EWhen::Any, true),
			S(H(EFrame::Rest, {-7.6,-1.,8.}, {.10,.90,-.42}, {.98,-.10,0.}, .16, {-.84,-.40,-.36}), H(EFrame::Rest, {7.6,-1.,8.}, {-.10,.90,-.42}, {-.98,-.10,0.}, .16, {.84,-.40,-.36}), {.15,.0,.10,.20,.0}, .8, 1.6, 3., EDo::Fit),
			S(M(OnHip), AtChin, {-.02,.02,.50,.10,.05,.06}, .9, 2., 4., EDo::Still, 0, .7),
		};

		// ------------------------------------------------------------------ idle, and not simply standing
		// Work is the top of the rail, or of the wall.
		static const FHand OverRail = H(EFrame::Work, {6.,11.,4.6}, {-.80,.58,-.12}, {-.10,-.10,-.98}, .34, {.90,-.30,-.30});
		static const FHand OverRailUnder = H(EFrame::Work, {-5.,9.,3.}, {.80,.58,-.12}, {.10,-.10,-.98}, .34, {-.90,-.30,-.30});
		static const FStep RailLean[] = {
			S(OverRailUnder, OverRail, {.40,.0,.55,-.12,.05,.0,.12}, 1.2, 7., 15.),
			S(OverRailUnder, OverRail, {.43,.03,-.60,.12,-.30,.05,.12}, 1.2, 5., 11.),
			S(M(Forearm), AtChin, {.36,-.04,-.50,-.06,.24,.10,.10}, 1.1, 4., 9.),
			S(M(FlatWide), FlatWide, {.10,.0,.20,-.06,-.10}, 1.1, 3., 7.),
		};
		static const FStep RailElbow[] = { // side on to it with the weight on one arm
			S(M(Pocket), Forearm, {.20,-.12,.75,-.06,-.30,.06,.05}, 1.1, 6., 13.),
			S(M(OnHip), Forearm, {.18,-.10,.75,-.05,.10,.06,.05}, 1.1, 5., 10.),
			S(M(Forearm), Forearm, {.30,.04,-.40,.02,.25,.0,.08}, 1.1, 4., 9.),
		};
		// Their back to a wall, the sole of one shoe up against it.
		static const FStep WallFoot[] = {
			S(M(Pocket), Pocket, {-.10,.0,-.95,.06,.0,.0,.03,1.}, 1.1, 7., 15.),
			S(M(FoldUnder), FoldOver, {-.09,.02,-.95,.02,.40,.0,.03,1.}, 1.1, 5., 11.),
			S(M(Pocket), AtChin, {-.08,.0,-.90,.08,-.32,.06,.03,1.}, 1.1, 3., 7., EDo::Still, 0, .6),
			S(M(Pocket), Pocket, {-.11,.0,.55,-.02,-.30,.0,.02}, 1.2, 5., 9.),
		};
		static const FStep WallArms[] = {
			S(M(FoldUnder), FoldOver, {-.11,.0,.55,.02,.0,.0,.03}, 1.1, 7., 15.),
			S(M(BackUnder), BackUnder, {-.08,.0,-.65,-.03,.36,.0,.03}, 1.2, 5., 10.),
			S(M(FoldUnder), FoldOver, {-.09,.02,-.90,.0,-.36,-.05,.03,1.}, 1.1, 5., 11., EDo::Still, 0, .7),
		};
		// Down on their heels with the forearms across the knees.
		static const FHand OverKnee = H(EFrame::Hip, {9.,47.,22.}, {-.42,.78,-.46}, {-.30,-.45,-.84}, .34, {.90,-.20,-.38});
		static const FStep SquatHeels[] = {
			S(M(OverKnee), OverKnee, {-.10,.0,.10,-.12,.05,.0,1.30}, 1.5, 7., 15.),
			S(M(H(EFrame::Hip, {2.,46.,20.}, {-.80,.50,-.34}, {-.30,-.60,-.74}, .50, {.92,-.10,-.38})), H(EFrame::Hip, {4.,49.,22.}, {-.80,.50,-.34}, {-.30,-.60,-.74}, .50, {.92,-.10,-.38}), {-.05,.0,-.10,.02,-.34,.0,1.30}, 1.2, 5., 11.),
			S(M(OverKnee), AtChin, {-.06,.03,.10,-.04,.30,.05,1.28}, 1.2, 3., 7., EDo::Still, 0, .6),
		};
		static const FHand PadKnees = Thing(EFrame::Hip, {-3.,41.,31.}, {-1.,0.,0.}, {0.,.55,-.83}, .20, {-.86,-.20,-.46});
		static const FStep SquatPad[] = {
			S(PadKnees, H(EFrame::Hip, {7.,37.,36.}, {-.52,.66,-.52}, {-.20,-.60,-.78}, .40, {.90,-.20,-.38}), {-.02,.0,.10,.20,-.03,.0,1.30}, 1.5, 3., 7., EDo::Tap),
			S(PadKnees, OverKnee, {-.12,.03,-.10,-.14,.32,.0,1.30}, 1.1, 3., 6.),
		};
		static const FHand SeatEdge = H(EFrame::Hip, {25.,8.,-1.}, {.10,.80,-.58}, {.05,-.50,-.86}, .40, {.66,-.74,-.10});
		static const FStep BenchEdge[] = { // hands on the edge beside them, shoulders up
			S(M(SeatEdge), SeatEdge, {.07,.0,.0,-.04,.20}, 1., 6., 13.),
			S(M(SeatEdge), SeatEdge, {.12,.02,.0,.16,-.12,.05}, 1., 5., 10.),
			S(M(Lap), SeatEdge, {.02,.05,.0,-.06,.40}, 1., 4., 9.),
		};
		// On the edge of whatever is there: a crate, a step, a low wall. Stoop is one for how low it is (SpaceDailyLife.cpp scales it).
		static const FStep LedgeEdge[] = {
			S(M(SeatEdge), SeatEdge, {-.30,.0,.0,-.20,.18,.0,1.}, 1.3, 6., 13.),
			S(M(Lap), Lap, {-.27,.02,.0,-.16,-.34,.0,1.}, 1., 5., 10.),
			S(M(SeatEdge), Lap, {-.22,.0,.0,-.02,.10,.06,1.}, 1., 4., 9.),
		};
		static const FStep LedgeKnees[] = {
			S(M(Knees), Knees, {.04,.0,.0,-.40,.06,.0,1.}, 1.4, 6., 13.),
			S(M(Knees), Knees, {.08,.03,.0,-.14,-.22,.0,1.}, 1.1, 5., 9.),
			S(M(Knees), AtChin, {.02,.0,.0,-.30,.16,.06,1.}, 1., 4., 8., EDo::Still, 0, .7),
			S(M(Lap), Lap, {-.30,.0,.0,-.24,.30,.0,1.}, 1.2, 3., 6., EDo::Still, 0, .7),
		};
		static const FStep LedgeArms[] = {
			S(M(FoldUnder), FoldOver, {-.32,.0,.0,-.22,.0,.0,1.}, 1.2, 7., 14.),
			S(M(FoldUnder), FoldOver, {-.28,.03,.0,-.14,.36,.05,1.}, 1., 5., 10.),
			S(M(Lap), OnNeck, {-.24,.0,.0,-.06,-.12,-.10,1.}, 1., 1.6, 3., EDo::Scratch, 0, .5),
		};
		static const FStep LedgeRoll[] = {
			S(M(Lap), RollLow, {-.22,.0,.0,-.06,.0,.0,1.}, 1., 2., 5.),
			S(M(Lap), RollMouth, {-.20,.0,.0,-.08,.0,.0,1.}, .8, .5, .8, EDo::Bite),
			S(M(SeatEdge), RollLow, {-.27,.0,.0,-.20,.32,.0,1.}, .9, 3., 7.),
			S(M(Lap), RollMouth, {-.20,.0,.0,-.08,.0,.0,1.}, .8, .5, .8, EDo::Bite),
		};
		static const FStep LedgePad[] = {
			S(PadLap, H(EFrame::Hip, {7.,21.,27.}, {-.52,.66,-.52}, {-.20,-.60,-.78}, .40, {.84,-.36,-.40}), {-.16,.0,.0,.12,-.04,.0,1.}, 1.1, 2., 5., EDo::Tap),
			S(PadLap, Lap, {-.18,.0,.0,.12,-.04,.0,1.}, .9, 4., 9.),
			S(PadLap, SeatEdge, {-.29,.03,.0,-.22,.36,.0,1.}, 1., 3., 6.),
		};
		static const FStep StretchUp[] = { // as high as it goes, down with a breath, a hand to the small of the back
			S(H(EFrame::Mouth, {-4.,-1.,31.}, {.88,.10,.46}, {.10,.20,.97}, .40, {-.88,.10,.46}), H(EFrame::Mouth, {4.,-1.,32.}, {-.88,.10,.46}, {-.10,.20,.97}, .40, {.88,.10,.46}), {-.13,.0,.0,-.12,.0}, 1.3, 1.4, 2.2),
			S(H(EFrame::Mouth, {3.,-1.,30.}, {.88,.10,.46}, {.10,.20,.97}, .40, {-.88,.10,.46}), H(EFrame::Mouth, {11.,-1.,30.}, {-.88,.10,.46}, {-.10,.20,.97}, .40, {.88,.10,.46}), {-.08,.10,.90,-.04,.10,.16}, 1., 1., 1.6, EDo::Still, 0, .7),
			S(Free, Free, {.05,.0,-.20,.10,.0}, 1.2, .8, 1.6),
			S(Free, H(EFrame::Hip, {7.,-15.,9.}, {-.45,.05,-.89}, {.10,.99,0.}, .20, {.92,-.38,0.}), {-.10,.05,.45,-.10,-.12}, 1., 2., 3.4),
			S(Free, Free, {.0,.0,-.55,-.02,.24}, .9, 4., 8.),
		};
		static const FStep StretchTwist[] = { // from the hips, to one side and the other
			S(M(OnHip), OnHip, {-.02,.34,.40,.0,.40}, 1.1, .8, 1.5),
			S(M(OnHip), OnHip, {-.02,-.34,-.40,.0,-.40}, 1.3, .8, 1.5),
			S(M(OnHip), OnHip, {-.16,.0,.0,-.18,.0}, 1.1, 1.2, 2.2),
			S(Free, Free, {.0,.0,.50,.02,-.12}, .9, 4., 8.),
		};
		static const FHand BoxHeld = Thing(EFrame::Chest, {-5.,25.,-24.}, {.80,-.60,0.}, {.05,.0,1.}, .50, {-.72,-.20,-.66});
		static const FHand BoxNear = Thing(EFrame::Chest, {-3.,23.,-14.}, {.80,-.60,0.}, {.05,-.05,1.}, .50, {-.72,-.20,-.66});
		static const FStep EatBox[] = {
			S(BoxHeld, Tip(EFrame::Other, {0.,-1.,8.}, {-.62,.50,-.60}, {-.50,-.80,-.20}, .55, {.80,-.16,-.58}), {.03,.0,.30,.22,.0}, .75, 1.2, 2.6, EDo::Stir),
			S(BoxNear, Tip(EFrame::Mouth, {0.,.8,-.3}, {-.76,.10,.64}, {-.45,-.88,.0}, .55, {.74,.0,-.67}), {.04,.0,.20,.10,.0}, .8, .4, .8, EDo::Bite),
			S(BoxHeld, H(EFrame::Chest, {9.,26.,-22.}, {-.60,.72,.10}, {-.60,-.70,-.20}, .55, {.80,-.16,-.58}), {.0,.02,-.45,-.03,.32}, .8, 2., 4.6),
		};

		// ------------------------------------------------------------------ two together
		// Work lies half way between them, at the height of the lower ribs, and is the same for both: what one reaches the other can.
		static const FHand ClaspArm = H(EFrame::Work, {-2.6,8.5,4.}, {-.10,.99,.06}, {-.99,-.10,0.}, .58, {.72,-.42,-.55});
		static const FStep Clasp[] = { // hand to forearm
			S(Free, ClaspArm, {.09,-.10,.20,.02,.0,.05}, .8, 1.1, 1.7, EDo::Pat),
			S(Free, Free, {.0,.0,-.35,-.02,.0}, .8, 2.5, 5.),
		};
		static const FStep ClaspBoth[] = { // and the other hand to their shoulder
			S(H(EFrame::Work, {-15.,19.,25.}, {.20,.88,.42}, {.55,.30,-.78}, .24, {-.80,-.40,-.44}), ClaspArm, {.08,-.02,.20,.02,.0,.07}, .9, 1.3, 2.1, EDo::Pat),
			S(Free, Free, {.0,.0,.40,-.02,.0}, .8, 2.5, 5.),
		};
		// The thing changes hands at Work: it leaves the first one's as it comes into the second's (SpaceDailyPair.cpp).
		static const FHand GiveAt = H(EFrame::Work, {1.,-4.,6.}, {-.12,.95,.28}, {-.42,-.20,.88}, .34, {.66,-.52,-.54});
		static const FHand HeartHand = H(EFrame::Chest, {-5.,17.5,-12.}, {-.90,.02,.40}, {-.06,-1.,0.}, .14, {.84,-.16,-.52});
		static const FHand ToPocket = H(EFrame::Hip, {15.,2.,2.}, {-.20,.10,-.97}, {-1.,0.,0.}, .5, {.45,-.88,0.});
		static const FStep GiveOut[] = {
			S(Free, GiveAt, {.09,-.08,.30,.06,.0}, .85, 5., 6.),
			S(Free, OpenLow, {.02,.0,-.40,-.02,.0}, .7, 1.2, 2., EDo::Speak),
			S(Free, Free, {.0,.0,.40,.02,.0,.05}, .8, 20., 30.),
			S(Free, ToPocket, {}, .7, .1, .2, EDo::Still, StowR, 0.),
		};
		static const FStep GiveTake[] = { // taken, looked at, thanked for, and eaten
			S(Free, H(EFrame::Work, {3.,-3.,8.}, {-.16,.97,.10}, {-.50,-.10,-.86}, .40, {.70,-.48,-.54}), {.08,-.08,-.30,.12,.0}, .85, 5., 6.),
			S(H(EFrame::Chest, {-5.,26.,-24.}, {.62,.74,.24}, {.40,-.30,.86}, .35), RollLow, {.03,.0,.35,.28,.0}, .8, 1.2, 2.2, EDo::Fit),
			S(M(HeartHand), RollLow, {.06,.0,-.20,.10,.0}, .8, .7, 1.1),
			S(Free, RollMouth, {.04,.0,.0,.06,.0}, .8, .5, .8, EDo::Bite),
			S(Free, RollLow, {.0,.0,-.45,.02,.0,-.05}, .8, 2.6, 4.4),
			S(Free, RollMouth, {.04,.0,.0,.06,.0}, .8, .5, .8, EDo::Bite),
			S(Free, RollLow, {.0,.0,.40,-.02,.10}, .8, 20., 30.),
			S(Free, ToPocket, {}, .7, .1, .2, EDo::Still, GetR|StowR, 0.),
		};
		// One pad between two: held out flat for both of them.
		static const FHand PadShared = Thing(EFrame::Work, {-7.,-9.,6.}, {-1.,.10,0.}, {.05,.34,-.94}, .20, {-.62,-.52,-.58});
		static const FStep ShowPad[] = {
			S(PadShared, H(EFrame::Work, {4.,-8.,11.}, {-.50,.72,-.48}, {-.20,-.50,-.84}, .55, {.80,-.36,-.48}), {.08,.04,.30,.26,-.06}, .85, 2., 4.4, EDo::Tap),
			S(PadShared, OpenLow, {.05,.0,-.40,.0,.0}, .75, 1.6, 3.2, EDo::Speak),
			S(PadShared, OnHip, {.06,.02,.45,.24,-.06}, .8, 2., 4.),
		};
		static const FStep LookPad[] = {
			S(M(OnHip), OnHip, {.17,.03,-.30,.26,-.02,.06}, .9, 2.4, 5.),
			S(Free, H(EFrame::Work, {-2.,-6.,13.}, {-.20,.80,-.56}, {-.30,-.52,-.80}, .62, {.80,-.36,-.48}), {.16,-.04,.40,.26,.03}, .8, 1.6, 3.2, EDo::Tap),
			S(M(FoldUnder), AtChin, {.12,.0,-.45,.22,-.03,.05}, .9, 2.4, 5.),
			S(Free, OpenLow, {.04,.0,.45,-.01,.0}, .75, 1.6, 3., EDo::Speak, 0, .8),
		};
		static const FStep ArgueJab[] = {
			S(Free, Pointed(H(EFrame::Chest, {8.,38.,-10.}, {-.12,.96,.24}, {-.70,.10,-.70}, .74, {.76,-.40,-.52})), {.13,-.10,.55,-.03,.0}, .5, 1.6, 3.2, EDo::Jab, 0, 1., EWhen::Speaking),
			S(M(OpenLow), OpenLow, {.10,.0,-.40,-.04,.0,.07}, .5, 1.2, 2.6, EDo::SpeakBoth, 0, 1., EWhen::Speaking),
			S(M(OnHip), H(EFrame::Chest, {21.,30.,-8.}, {.12,.80,.58}, {-.60,.36,.70}, .20), {.06,.06,.50,-.05,-.12}, .55, 1.2, 2.4, EDo::Speak, 0, .8, EWhen::Speaking),
			S(M(OnHip), OnHip, {-.05,.05,-.60,-.06,.42,.0}, .8, 2., 4., EDo::Still, 0, 1., EWhen::Listening),
			S(M(FoldUnder), FoldOver, {-.06,-.05,.60,-.02,-.10,.10}, .9, 3., 6., EDo::HeadShake, 0, .9, EWhen::Listening),
			S(Free, H(EFrame::Mouth, {3.,3.,9.}, {-.80,.02,.60}, {-.05,-.90,-.42}, .22, {.82,.30,-.48}), {.02,.0,-.40,.30,.0}, .8, 1.2, 2.2, EDo::Still, 0, .5, EWhen::Listening),
		};
		static const FStep ArguePalms[] = {
			S(M(OpenHigh), OpenHigh, {-.03,.04,.40,-.05,.0,.10}, .5, 1.4, 2.8, EDo::SpeakBoth, 0, 1., EWhen::Speaking),
			S(Free, H(EFrame::Chest, {-3.,33.,-17.}, {-.86,.42,.28}, {-.40,-.10,-.90}, .16, {.80,-.20,-.56}), {.08,-.06,-.50,-.03,.0}, .5, 1.2, 2.4, EDo::Swipe, 0, .9, EWhen::Speaking),
			S(M(Steeple), Steeple, {.09,.0,.30,.0,.0}, .6, 1.4, 2.8, EDo::Speak, 0, .8, EWhen::Speaking),
			S(Free, Free, {-.02,.16,.60,.10,.50}, .8, 1.8, 3.6, EDo::HeadShake, 0, 1., EWhen::Listening),
			S(M(Belt), Belt, {-.05,.0,-.55,-.05,.0,-.08}, .9, 2.4, 5., EDo::Still, 0, .9, EWhen::Listening),
		};
		static const FStep LaughBelly[] = {
			S(Free, H(EFrame::Chest, {-1.,17.,-35.}, {-.94,.06,-.10}, {-.05,-1.,0.}, .20, {.86,-.20,-.46}), {-.12,.03,.30,-.24,.0,.08}, .45, 1.2, 2., EDo::Laugh), // (first the head goes back: bent over from the start it was a stomach ache)
			S(Free, H(EFrame::Hip, {15.,13.,-6.}, {-.12,.60,-.78}, {-.30,-.86,-.42}, .20, {.70,-.68,-.10}), {.36,.05,-.30,-.26,.0,.07,.16}, .6, 1.4, 2.3, EDo::Laugh, 0, .9),
			S(Free, H(EFrame::Mouth, {3.5,4.5,3.}, {-.70,.10,.70}, {-.30,-.94,0.}, .42, {.72,.10,-.68}), {.02,.0,.40,.08,-.10}, .8, .8, 1.4, EDo::Scratch, 0, .6),
			S(Free, Free, {-.02,.0,-.50,-.04,.06,-.05}, .8, 4., 8.),
		};
		static const FHand ClapHand = H(EFrame::Chest, {4.,30.,-20.}, {-.30,.86,.40}, {-.95,-.20,0.}, .12);
		static const FStep LaughBack[] = {
			S(Free, HeartHand, {-.19,.0,-.30,-.32,.05,.0}, .5, 1.5, 2.4, EDo::Laugh),
			S(M(ClapHand), ClapHand, {.13,.0,.40,-.06,.0,.07}, .5, 1., 1.6, EDo::Clap, 0, .8),
			// (It comes back to them once more. They were done after a second, and looked blank beside somebody who was bent double.)
			S(M(Belt), HeartHand, {-.13,.06,-.45,-.22,.12,.05}, .6, 1.2, 1.9, EDo::Laugh),
			S(Free, Free, {.03,.0,.45,.04,-.08,.05}, .8, 4., 8.),
		};
		// Down before somebody in a chair, one hand on their own knee and one held out to theirs.
		static const FStep KneelFriend[] = {
			S(OnKnee, H(EFrame::Work, {4.,13.,40.}, {-.15,.94,-.10}, {-.05,-.10,-.99}, .26, {.80,-.46,-.38}), {-.30,.0,.0,-.24,.05}, 1., 4., 8.),
			S(OnKnee, H(EFrame::Chest, {14.,31.,-22.}, {-.18,.94,.20}, {-.40,-.05,.92}, .22), {-.32,.02,.0,-.26,.0,.05}, .8, 1.6, 3.4, EDo::Speak, 0, 1., EWhen::Speaking),
			S(OnKnee, H(EFrame::Work, {14.,-8.,34.}, {-.34,.86,-.36}, {-.40,-.40,-.80}, .32, {.84,-.40,-.34}), {-.34,-.02,.0,-.22,-.05,.07}, .9, 3., 6., EDo::Still, 0, 1., EWhen::Listening),
		};

		// ------------------------------------------------------------------ about the player
		static const FStep NodTo[] = {
			S(Free, Free, {.01,.0,.20,-.09,.0}, .32, .04, .10),
			S(Free, Free, {.07,.0,.20,.32,.0,.03}, .32, .10, .18),
			S(Free, Free, {.0,.0,.25,-.03,.0}, .4, 3., 5.),
		};
		static const FStep NodHand[] = { // the chin up first, a small hand with it, and down
			S(Free, H(EFrame::Chest, {24.,25.,-8.}, {-.05,.35,.93}, {-.15,.92,-.35}, .18, {.80,-.44,-.42}), {-.03,.0,-.20,-.20,.0,.04}, .42, .18, .32),
			S(Free, H(EFrame::Chest, {25.,24.,-6.}, {-.16,.32,.93}, {-.15,.92,-.35}, .18, {.80,-.44,-.42}), {.06,.0,-.20,.26,.0,.04}, .34, .35, .7),
			S(Free, Free, {.0,.0,.30,-.02,.0}, .7, 4., 7.),
		};
		static const FStep Pardon[] = { // out of the way, a hand up for it
			S(Free, H(EFrame::Chest, {19.,27.,-14.}, {-.06,.40,.91}, {-.20,.90,-.38}, .16, {.78,-.46,-.42}), {-.04,.06,.45,.08,-.05,.04}, .45, .8, 1.3),
			S(Free, H(EFrame::Chest, {28.,30.,-24.}, {.50,.86,.05}, {-.30,.15,.94}, .18, {.70,-.58,-.42}), {.05,.10,.50,.06,-.05}, .6, .7, 1.2, EDo::Still, 0, .7),
			S(Free, Free, {.0,.0,-.30,.0,.0}, .8, 4., 7.),
		};
		static const FHand PalmOut = H(EFrame::Chest, {25.,26.,8.}, {.04,.12,.99}, {-.10,.98,-.14}, .12, {.46,-.30,-.84});
		static const FHand PalmOutLow = H(EFrame::Chest, {23.,28.,-1.}, {.06,.24,.97}, {-.10,.95,-.26}, .14, {.52,-.32,-.79});
		static const FStep BackOff[] = { // both palms shown, eyes on the weapon
			S(M(PalmOut), PalmOut, {-.10,.0,-.30,-.02,.0,.0,.06}, .38, 2.4, 4.4),
			S(M(PalmOutLow), PalmOutLow, {-.12,.03,.30,.0,.0,.0,.08}, .6, 2.4, 4.4, EDo::Tremble),
		};
		static const FStep BackOffOne[] = { // one hand out before them, the other across
			S(M(FoldUnder), H(EFrame::Chest, {15.,33.,4.}, {.0,.18,.98}, {-.08,.97,-.20}, .10, {.50,-.34,-.80}), {-.09,.16,-.45,-.02,-.12,.0,.07}, .40, 2.4, 4.6, EDo::Tremble),
			S(M(PalmOut), PalmOutLow, {-.12,.05,.30,.0,-.04,.0,.08}, .6, 2.4, 4.4),
		};
