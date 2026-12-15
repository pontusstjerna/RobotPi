// Passive dock. Local frame: face plane at x=0, robot arrives from -x, floor at z=0.
// Prints as modelled, back against a wall in use. Included by microbot.scad.

module dock() {
    difference() {
        union() {
            // contact block
            translate([0, -dock_half_w, 0]) cube([dock_block_t, 2*dock_half_w, dock_block_h]);
            // sight wall
            translate([dock_block_t - dock_wall_t, -dock_half_w, 0]) cube([dock_wall_t, 2*dock_half_w, dock_h]);
            // funnel arms
            for (s = [-1, 1]) scale([1, s, 1]) linear_extrude(dock_arm_h) polygon([
                [0, dock_throat], [-dock_arm_l, dock_mouth],
                [-dock_arm_l, dock_mouth + dock_arm_t], [0, dock_half_w]]);
        }
        // spring contacts
        for (z = strip_zs) translate([-1, 0, z]) rotate([0, 90, 0])
            cylinder(d = pogo_hole_d, h = dock_block_t + 2);
        // wiring pocket in the back, gabled so it prints without support, open to the floor
        translate([dock_face_t, 0, 0]) rotate([90, 0, 90]) linear_extrude(dock_block_t)
            polygon([[-8, -1], [8, -1], [8, dock_block_h - 10], [0, dock_block_h - 2], [-8, dock_block_h - 10]]);
        // sight mark
        translate([dock_block_t - dock_wall_t - 1, -mark_w/2, dock_block_h + 6])
            cube([1.8, mark_w, dock_h - dock_block_h - 10]);
        // wall screws
        for (y = [-1, 1] * (dock_half_w - 8)) translate([0, y, dock_h - 10]) rotate([0, 90, 0])
            cylinder(d = 4, h = dock_block_t + 2);
    }
}
