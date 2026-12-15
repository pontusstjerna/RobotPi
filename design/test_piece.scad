// Fit test, ~15 min print. Included by microbot.scad.
//  - four M2.5 clearance holes on the Pi/UPS pattern (lay the boards on it)
//  - motor cradle section (motor should drop in snug and stand ~0.2 proud)
//  - two pillars with M2.5 self-tap pilots
//  - pad with a countersunk M2.5 hole (head should sit flush)
//  - D-shaft holes with 0 / 0.1 / 0.2 mm clearance (one notch = 0)
//  - upright tab: brass strip slit, spring contact hole, M2 pilot (all printed horizontally)

// Render-only: the test piece with numbered callouts (see the header comment order).
module test_piece_guide() {
    test_piece();
    labels = [["1", -37, 11.5], ["1", 37, 11.5], ["1", -37, -11.5], ["1", 37, -11.5],
              ["2", 0, 26], ["3", -18, 26], ["3", 18, 26], ["4", 37, 0],
              ["5", -16, -22], ["6", 13, -22], ["7", 18, -22], ["8", 23, -22]];
    color("red") for (l = labels) translate([l[1], l[2], 0]) linear_extrude(0.4)
        text(l[0], size = 4.5, halign = "center", valign = "center");
}

module d_hole(extra) {
    intersection() {
        circle(d = shaft_d + 2*extra);
        translate([-shaft_d, -shaft_d/2 - extra]) square([2*shaft_d, shaft_flat + 2*extra]);
    }
}

module test_piece() {
    t = 1.2;
    bar = 7;
    difference() {
        union() {
            // frame on the board outline
            linear_extrude(t) difference() {
                offset(r = 2) square([pcb_l - 4, pcb_w - 4], center = true);
                square([pcb_l - 2*bar, pcb_w - 2*bar], center = true);
            }
            // centre bar with the motor cradle section
            translate([-(chan_w + 2*wall)/2, -pcb_w/2, 0]) cube([chan_w + 2*wall, pcb_w, t]);
            for (s = [-1, 1]) translate([s*(chan_w/2 + wall/2), 0, t + chan_h/2])
                cube([wall, 10, chan_h], center = true);
            // pilot-hole pillars
            for (s = [-1, 1]) translate([s*18, pcb_w/2 - bar/2, 0]) cylinder(d = pillar_d, h = 7);
            // D-shaft block
            translate([-25, -pcb_w/2, 0]) cube([18, bar, 4]);
            // countersink pad, same thickness as the real plates
            translate([pcb_l/2 - bar, -4, 0]) cube([bar, 8, plate_t]);
            // upright tab
            translate([10, -pcb_w/2, 0]) cube([16, wall, 10]);
        }
        for (x = [-1, 1] * hole_dx/2, y = [-1, 1] * hole_dy/2) translate([x, y, -1])
            cylinder(d = m25_clear, h = t + 2);
        for (s = [-1, 1]) translate([s*18, pcb_w/2 - bar/2, 1]) cylinder(d = m25_pilot, h = 8);
        translate([pcb_l/2 - bar/2, 0, -1]) cylinder(d = m25_clear, h = plate_t + 2);
        translate([pcb_l/2 - bar/2, 0, plate_t]) mirror([0, 0, 1]) csk();
        for (i = [0 : 2]) translate([-20.5 + i*5, -pcb_w/2 + bar/2, -1])
            linear_extrude(6) d_hole(i * 0.1);
        translate([-25.5, -pcb_w/2 + bar/2 - 0.5, 3]) cube([2, 1, 2]);   // notch marks the 0.0 end
        translate([13, -pcb_w/2 + wall/2, t + 4.5]) cube([slit_w, wall + 2, strip_w + 0.6], center = true);
        translate([18, -pcb_w/2 - 1, t + 4.5]) rotate([-90, 0, 0]) cylinder(d = pogo_hole_d, h = wall + 2);
        translate([22.5, -pcb_w/2 - 1, t + 4.5]) rotate([-90, 0, 0]) cylinder(d = m2_pilot, h = wall + 2);
    }
}
