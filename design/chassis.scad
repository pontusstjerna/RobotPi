// Printed robot parts, modelled in place (robot frame). Included by microbot.scad.

// 90 degree countersink for a hole along Z. Wide end at z=0, narrowing towards +z.
// Mirror it for a head entering from above.
module csk() {
    translate([0, 0, -0.01]) cylinder(d1 = m25_csk_d + 0.02, d2 = m25_clear, h = csk_h + 0.01);
    translate([0, 0, -1]) cylinder(d = m25_csk_d + 0.02, h = 1);
}

// Lead-in cone for a threaded hole along Z. Mouth at z=0, narrowing towards +z.
// Mirror it for a screw entering from above.
module lead_in() {
    translate([0, 0, -0.01]) cylinder(d1 = lead_d, d2 = m25_pilot, h = lead_h + 0.01);
}

// Narrow part of the chassis, between the tyres.
module waist_2d() {
    hull() {
        for (y = [-1, 1] * (half_w - corner_r)) translate([deck_rear + corner_r, y]) circle(r = corner_r);
        for (y = [-1, 1] * (half_w - 0.01)) translate([shoulder_x0, y]) circle(r = 0.01);
    }
}

// Where the chassis widens ahead of the tyres (shared start of base and deck).
module shoulder_start_2d() {
    for (y = [-1, 1] * (half_w - 0.01)) translate([shoulder_x0, y]) circle(r = 0.01);
    for (y = [-1, 1] * (shoulder_w - 0.01)) translate([shoulder_x1, y]) circle(r = 0.01);
}

module base_outline() {
    waist_2d();
    hull() {
        shoulder_start_2d();
        for (y = [-1, 1] * (shoulder_w - 0.01)) translate([taper_x, y]) circle(r = 0.01);
        for (y = [-1, 1] * (nose_w/2 - 1)) translate([nose_x - 1, y]) circle(r = 1);
    }
}

module nose_wall_2d() {
    intersection() {
        difference() {
            base_outline();
            offset(delta = -wall) base_outline();
        }
        translate([taper_x, -shoulder_w - 1]) square([nose_x - taper_x + 1, 2*shoulder_w + 2]);
    }
}

// Base plate: motor cradle at the rear, deck pillars, slot and axle rib for the front wheel,
// nose wall with the charge strips and the aiming fin. Prints as modelled (plate on the bed).
module base() {
    difference() {
        union() {
            translate([0, 0, plate_bot]) linear_extrude(plate_t, convexity = 4) base_outline();
            // motor cradle walls
            for (s = [-1, 1]) translate([s*(chan_w/2 + wall/2), 0, plate_top + chan_h/2])
                cube([wall, 2*half_w, chan_h], center = true);
            // deck screw pillars: two on the shoulders, one behind the cradle
            for (s = [-1, 1]) translate([pillar_fx, s*pillar_fy, plate_top]) cylinder(d = pillar_d, h = chan_h);
            translate([rear_px, 0, plate_top]) cylinder(d = rear_pillar_d, h = chan_h);
            // axial stop between the motors, with a thin fin that keeps their terminals apart
            translate([0, 0, plate_top + stop_h/2]) cube([chan_w + 0.02, motor_gap, stop_h], center = true);
            if (divider_t > 0) translate([-chan_w/2 - 0.01, -divider_t/2, plate_top + stop_h - 0.01])
                cube([chan_w + 0.02, divider_t, chan_h - stop_h - 1]);
            // rib that carries the front axle
            translate([fw_x - fw_rib_w/2, -shoulder_w, plate_top - 0.01]) cube([fw_rib_w, 2*shoulder_w, fw_rib_h + 0.01]);
            // nose wall
            translate([0, 0, plate_bot]) linear_extrude(nose_top - plate_bot, convexity = 6) nose_wall_2d();
            // aiming fin on the nose, seen edge-on by the camera
            translate([nose_x - wall, 0, 0]) rotate([90, 0, 90]) linear_extrude(wall) polygon([
                [-fin_base_w/2, nose_top - 0.01], [fin_base_w/2, nose_top - 0.01],
                [fin_tip_w/2, fin_top_z], [-fin_tip_w/2, fin_top_z]]);
        }
        // motor wires out the front, towards the H-bridge
        translate([chan_w/2 + wall/2, 0, plate_top + stop_h + chan_h/2])
            cube([wall + 1, motor_gap + 2, chan_h], center = true);
        // front deck screws (self-tapping, from above)
        for (s = [-1, 1]) translate([pillar_fx, s*pillar_fy, plate_bot - 1])
            cylinder(d = m25_pilot, h = plate_t + chan_h + 2);
        for (s = [-1, 1]) translate([pillar_fx, s*pillar_fy, plate_top + chan_h]) mirror([0, 0, 1]) lead_in();
        // rear deck screw: comes up from below, head sunk rear_sink into the base
        translate([rear_px, 0, plate_bot - 1]) {
            cylinder(d = m25_clear, h = plate_t + chan_h + 2);
            cylinder(d = m25_csk_d + 0.02, h = 1 + rear_sink);
            translate([0, 0, 1 + rear_sink]) csk();
        }
        // front wheel slot and axle hole (filament pushed in from either side)
        translate([fw_x, 0, plate_top]) cube([2*(fw_r + fw_gap_r), fw_w + 2*fw_gap_side, 2*plate_t + 2*fw_rib_h + 2], center = true);
        translate([fw_x, 0, fw_z]) rotate([90, 0, 0]) cylinder(d = fw_axle_hole, h = 2*shoulder_w + 2, center = true);
        // chin: chamfer under the nose tip so it slides if it touches down
        translate([nose_x, 0, plate_bot]) rotate([0, 45, 0])
            cube([nose_chin*sqrt(2), nose_w - 4, nose_chin*sqrt(2)], center = true);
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
    waist_2d();
    hull() {
        shoulder_start_2d();
        for (y = [-1, 1] * (shoulder_w - corner_r)) translate([deck_front - corner_r, y]) circle(r = corner_r);
    }
}

// Deck: clamps the motors, carries the Pi/UPS stack. Prints as modelled.
module deck() {
    // the front wheel pokes up through a notch in the front edge
    notch_r  = fw_r + fw_gap_r;
    notch_x0 = fw_x - sqrt(notch_r*notch_r - pow(deck_bot - fw_z, 2));
    difference() {
        union() {
            translate([0, 0, deck_bot]) linear_extrude(deck_t, convexity = 4) deck_outline();
            for (x = boss_xs, y = [-1, 1] * hole_dy/2) translate([x, y, deck_top])
                cylinder(d = boss_d, h = boss_h - (x == rear_boss_x ? cam_tab_t : 0));
            // post for the rear deck screw
            translate([rear_px, 0, deck_top - 0.01]) cylinder(d = rear_post_d, h = rear_post_h + 0.01);
        }
        // stack screws come up from below, heads sunk stack_sink into the deck and boss
        for (x = boss_xs, y = [-1, 1] * hole_dy/2) translate([x, y, deck_bot - 1]) {
            cylinder(d = m25_clear, h = deck_t + boss_h + 2);
            cylinder(d = m25_csk_d + 0.02, h = 1 + stack_sink);
            translate([0, 0, 1 + stack_sink]) csk();
        }
        // front screws down into the base pillars
        for (s = [-1, 1]) {
            translate([pillar_fx, s*pillar_fy, deck_bot - 1]) cylinder(d = m25_clear, h = deck_t + 2);
            translate([pillar_fx, s*pillar_fy, deck_top]) mirror([0, 0, 1]) csk();
        }
        // rear screw from below threads into the post
        translate([rear_px, 0, deck_bot - 1]) cylinder(d = m25_pilot, h = deck_t + rear_post_h + 2);
        translate([rear_px, 0, deck_bot]) lead_in();
        // front wheel notch
        translate([notch_x0, -fw_w/2 - fw_gap_side - 0.75, deck_bot - 1])
            cube([deck_front - notch_x0 + 1, fw_w + 2*fw_gap_side + 1.5, deck_t + 2]);
        // wires from the Pi header down to the H-bridge, either side of the stack
        for (s = [-1, 1]) translate([wire_slot_x, s*(shoulder_w - 2 - wire_slot[1]/2), deck_bot + deck_t/2])
            cube([wire_slot[0], wire_slot[1], deck_t + 2], center = true);
    }
}

// Camera pose: origin on the PCB back face at the lower hole row, +x = viewing direction.
module cam_frame() { translate([cam_cx, 0, cam_cz]) rotate([0, cam_tilt, 0]) children(); }
module cam_frame_2d() { translate([cam_cx, cam_cz]) rotate(-cam_tilt) children(); }

// Camera mast between the drive wheels: the tab is clamped between the rear bosses and the
// UPS board. The camera board slides into a slot at the top from the robot's left (+y):
// its top edge runs in a channel, its bottom edge sits on a ledge, the right end is closed,
// and it drops behind a small bump at the left end. Prints on its side, closed end down.
module mast_bar_2d(z0, z1) {     // back rest: from the mast face to the back of the PCB
    hull() {
        cam_frame_2d() translate([-slot_fit - 0.01, z0]) square([0.01, z1 - z0]);
        translate([mast_x1 - 0.01, cam_cz + z0*cos(cam_tilt)]) square([0.01, (z1 - z0)*cos(cam_tilt)]);
    }
}

module mast_slot_2d() {
    mast_bar_2d(cam_b1 - slot_back, slot_top);
    mast_bar_2d(cam_b0 - slot_floor, cam_b0 + slot_back);
    cam_frame_2d() {
        translate([-slot_fit - 0.01, cam_b1 + slot_lift]) square([slot_x1 + slot_fit + 0.01, slot_roof]);   // roof
        translate([cam_pcb_t + slot_fit, cam_b1 - slot_grip]) square([slot_lip_t, slot_top - cam_b1 + slot_grip]);   // front lip
        translate([-slot_fit - 0.01, cam_b0 - slot_floor]) square([cam_pcb_t + slot_fit + 0.01, slot_floor]);   // ledge
    }
}

module cam_mast() {
    tab_x1 = rear_boss_x + boss_d/2 + 0.75;
    difference() {
        union() {
            rotate([90, 0, 0]) linear_extrude(mast_w, center = true, convexity = 8) {
                translate([mast_x0, cam_tab_z0]) square([tab_x1 - mast_x0, cam_tab_t]);
                translate([mast_x0, cam_tab_z0]) square([mast_t, mast_top - cam_tab_z0]);
                // gusset in the corner (clear of the UPS board edge)
                polygon([[mast_x1 - 0.01, ups_bot - 0.01], [mast_x1 + cam_plate_gap - 0.5, ups_bot - 0.01],
                         [mast_x1 - 0.01, ups_bot + cam_plate_gap - 0.5]]);
                mast_slot_2d();
            }
            // closed end on the right
            translate([0, -mast_w/2 + slot_end_t, 0]) rotate([90, 0, 0]) linear_extrude(slot_end_t) hull() {
                mast_bar_2d(cam_b0 - slot_floor, slot_top);
                cam_frame_2d() translate([0, cam_b0 - slot_floor]) square([slot_x1, slot_top - cam_b0 + slot_floor]);
            }
            // pocket for the bottom corner at the closed end, so the bottom edge cannot swing forward
            translate([0, -cam_w/2 + slot_corner, 0]) rotate([90, 0, 0])
                linear_extrude(mast_w/2 - cam_w/2 + slot_corner) cam_frame_2d() {
                    translate([cam_pcb_t + slot_fit, cam_b0 - slot_floor]) square([slot_lip_t, slot_floor + slot_corner]);
                    translate([0, cam_b0 - slot_floor]) square([slot_x1, slot_floor]);
                }
            // latch bump at the left end of the ledge
            translate([0, mast_w/2, 0]) rotate([90, 0, 0]) linear_extrude(mast_w/2 - cam_w/2 - latch_play)
                cam_frame_2d() translate([-slot_fit, cam_b0 - 0.01]) square([cam_pcb_t + slot_fit, latch_h + 0.01]);
        }
        // stack screws
        for (y = [-1, 1] * hole_dy/2) translate([rear_boss_x, y, cam_tab_z0 - 1])
            cylinder(d = m25_clear, h = cam_tab_t + 2);
    }
}

// Front wheel: a plain disc with chamfered tread edges, rolling on a filament axle. Prints flat.
module front_wheel() {
    translate([fw_x, 0, fw_z]) rotate([90, 0, 0]) difference() {
        hull() {
            cylinder(r = fw_r, h = fw_w - 2*fw_crown, center = true, $fn = 96);
            cylinder(r = fw_r - fw_crown, h = fw_w, center = true, $fn = 96);
        }
        cylinder(d = fw_bore, h = fw_w + 2, center = true);
    }
}

// ---- print orientations ----
module print_base()        { translate([0, 0, -plate_bot]) base(); }
module print_deck()        { translate([0, 0, -deck_bot]) deck(); }
module print_cam_mast()    { translate([0, 0, mast_w/2]) rotate([90, 0, 0]) cam_mast(); }
module print_front_wheel() { translate([0, 0, fw_w/2]) rotate([-90, 0, 0]) translate([-fw_x, 0, -fw_z]) front_wheel(); }
