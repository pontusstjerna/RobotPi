// Printed robot parts, modelled in place (robot frame). Included by microbot.scad.

// 90 degree countersink for a hole along Z. Wide end at z=0, narrowing towards +z.
// Mirror it for a head entering from above.
module csk() {
    translate([0, 0, -0.01]) cylinder(d1 = m25_csk_d + 0.02, d2 = m25_clear, h = csk_h + 0.01);
    translate([0, 0, -1]) cylinder(d = m25_csk_d + 0.02, h = 1);
}

module base_outline() {
    hull() {
        for (y = [-1, 1] * (half_w - corner_r)) translate([deck_rear + corner_r, y]) circle(r = corner_r);
        for (y = [-1, 1] * (half_w - 0.01)) translate([taper_x, y]) circle(r = 0.01);
        for (y = [-1, 1] * (nose_w/2 - 1)) translate([nose_x - 1, y]) circle(r = 1);
    }
}

module nose_wall_2d() {
    intersection() {
        difference() {
            base_outline();
            offset(delta = -wall) base_outline();
        }
        translate([taper_x, -half_w - 1]) square([nose_x - taper_x + 1, 2*half_w + 2]);
    }
}

// Base plate: motor cradle, deck pillars, nose wall with the charge strips.
// Prints as modelled (plate on the bed).
module base() {
    difference() {
        union() {
            translate([0, 0, plate_bot]) linear_extrude(plate_t) base_outline();
            // motor cradle walls
            for (s = [-1, 1]) translate([s*(chan_w/2 + wall/2), 0, plate_top + chan_h/2])
                cube([wall, 2*half_w, chan_h], center = true);
            // deck screw pillars
            for (sx = [-1, 1], sy = [-1, 1]) translate([sx*pillar_x, sy*pillar_y, plate_top])
                cylinder(d = pillar_d, h = chan_h);
            // axial stop between the motors
            translate([0, 0, plate_top + stop_h/2]) cube([chan_w + 0.02, motor_gap, stop_h], center = true);
            // nose wall
            translate([0, 0, plate_bot]) linear_extrude(nose_top - plate_bot) nose_wall_2d();
        }
        // motor wires out the back, towards the H-bridge
        translate([-chan_w/2 - wall/2, 0, plate_top + stop_h + chan_h/2])
            cube([wall + 1, motor_gap + 2, chan_h], center = true);
        // deck screws (self-tapping)
        for (sx = [-1, 1], sy = [-1, 1]) translate([sx*pillar_x, sy*pillar_y, plate_bot - 1])
            cylinder(d = m25_pilot, h = plate_t + chan_h + 2);
        // skid screws, from above
        for (x = skid_xs) {
            translate([x, 0, plate_bot - 1]) cylinder(d = m25_clear, h = plate_t + 2);
            translate([x, 0, plate_top]) mirror([0, 0, 1]) csk();
        }
        // charge strips: groove on the front, slits to fold the ends through
        for (z = strip_zs) {
            translate([nose_x - groove_d, -slit_y - slit_w/2, z - strip_w/2 - 0.2])
                cube([groove_d + 1, 2*slit_y + slit_w, strip_w + 0.4]);
            for (y = [-1, 1] * slit_y) translate([nose_x - wall/2, y, z])
                cube([wall + 2, slit_w, strip_w + 0.6], center = true);
        }
    }
}

module deck_outline() {
    hull() for (x = [deck_rear + corner_r, deck_front - corner_r], y = [-1, 1] * (half_w - corner_r))
        translate([x, y]) circle(r = corner_r);
}

// Deck: clamps the motors, carries the Pi/UPS stack. Prints as modelled.
module deck() {
    difference() {
        union() {
            translate([0, 0, deck_bot]) linear_extrude(deck_t) deck_outline();
            for (x = boss_xs, y = [-1, 1] * hole_dy/2) translate([x, y, deck_top])
                cylinder(d = boss_d, h = boss_h - (x == front_boss_x ? cam_tab_t : 0));
        }
        // stack screws come up from below, countersunk into the deck underside
        for (x = boss_xs, y = [-1, 1] * hole_dy/2) translate([x, y, deck_bot - 1]) {
            cylinder(d = m25_clear, h = deck_t + boss_h + 2);
            translate([0, 0, 1]) csk();
        }
        // screws into the base pillars
        for (sx = [-1, 1], sy = [-1, 1]) translate([sx*pillar_x, sy*pillar_y, deck_bot - 1])
            cylinder(d = m25_clear, h = deck_t + 2);
        for (sx = [-1, 1], sy = [-1, 1]) translate([sx*pillar_x, sy*pillar_y, deck_top])
            mirror([0, 0, 1]) csk();
        // wires from the Pi header down to the H-bridge
        translate([boss_xs[0] + 1.5, 0, deck_bot + deck_t/2]) cube([6, 12, deck_t + 2], center = true);
    }
}

// Camera bracket: tab is clamped between the front bosses and the UPS board.
// Prints on its side (see print_cam_bracket).
module cam_bracket() {
    plate_top_z = cam_top_z + 0.5;
    difference() {
        rotate([90, 0, 0]) linear_extrude(cam_bracket_w, center = true, convexity = 6) {
            translate([front_boss_x - boss_d/2 - 0.75, cam_tab_z0])
                square([cam_plate_x1 - front_boss_x + boss_d/2 + 0.75, cam_tab_t]);
            translate([cam_plate_x0, cam_tab_z0]) square([wall, plate_top_z - cam_tab_z0]);
            translate([cam_plate_x1 - 0.01, cam_hole_zs[0] - 2.5]) square([cam_rib + 0.01, plate_top_z - cam_hole_zs[0] + 2.5]);
            translate([cam_plate_x1 - 0.01, cam_hole_zs[1] - 2.5]) square([cam_rib + 0.01, 5]);
        }
        // stack screws
        for (y = [-1, 1] * hole_dy/2) translate([front_boss_x, y, cam_tab_z0 - 1])
            cylinder(d = m25_clear, h = cam_tab_t + 2);
        // camera screws (M2 self-tapping from the front)
        for (y = [-1, 1] * cam_hole_dy/2, z = cam_hole_zs) translate([cam_plate_x0 - 1, y, z])
            rotate([0, 90, 0]) cylinder(d = m2_pilot, h = wall + cam_rib + 2);
        // FPC cable window
        translate([cam_plate_x0 - 1, -9, cam_bot_z + 0.3]) cube([wall + 2, 18, cam_hole_zs[1] - 3 - cam_bot_z - 0.3]);
    }
}

// Skid peg, screwed on from above the base plate. Prints dome-up.
module skid(i) {
    clear = i == 0 ? skid_rear_clear : skid_front_clear;
    difference() {
        hull() {
            translate([skid_xs[i], 0, plate_bot - 1]) cylinder(d = skid_d, h = 1);
            translate([skid_xs[i], 0, clear + skid_d/2]) sphere(d = skid_d);
        }
        translate([skid_xs[i], 0, plate_bot - 8]) cylinder(d = m25_pilot, h = 9);
    }
}

// ---- print orientations ----
module print_base()        { translate([0, 0, -plate_bot]) base(); }
module print_deck()        { translate([0, 0, -deck_bot]) deck(); }
module print_cam_bracket() { translate([0, 0, cam_bracket_w/2]) rotate([90, 0, 0]) cam_bracket(); }
module print_skid(i)       { translate([-skid_xs[i], 0, plate_bot]) rotate([180, 0, 0]) skid(i); }
