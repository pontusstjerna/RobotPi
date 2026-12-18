// Dummy blocks for the bought components, in the robot frame. Included by microbot.scad.

module motor(side) {           // side = +1 left, -1 right
    mirror([0, side < 0 ? 1 : 0, 0]) {
        color("silver") translate([-motor_w/2, motor_face_y - gearbox_l, axle_z - motor_h/2])
            cube([motor_w, gearbox_l, motor_h]);
        color("dimgray") intersection() {
            translate([0, motor_gap/2, axle_z]) rotate([-90, 0, 0])
                cylinder(d = motor_w, h = motor_body_l - gearbox_l);
            translate([-motor_w/2, motor_gap/2, axle_z - motor_h/2])
                cube([motor_w, motor_body_l, motor_h]);
        }
        color("goldenrod") translate([-4, motor_gap/2 - 1.5, axle_z - 1]) cube([8, 1.5, 2]);
        color("silver") translate([0, motor_face_y, axle_z]) rotate([-90, 0, 0])
            cylinder(d = shaft_d, h = shaft_l);
    }
}

module wheel(side) {
    color([0.15, 0.15, 0.15]) mirror([0, side < 0 ? 1 : 0, 0])
        translate([0, wheel_y0, axle_z]) rotate([-90, 0, 0]) cylinder(d = wheel_d, h = wheel_w);
}

module battery() {
    color("lightsteelblue") translate([stack_x - bat[0]/2, -bat[1]/2, ups_bot + pcb_t]) cube(bat);
}

module ups_board() {
    color("darkslategray") translate([stack_x - pcb_l/2, -pcb_w/2, ups_bot]) cube([pcb_l, pcb_w, pcb_t]);
    color("goldenrod") for (x = boss_xs, y = [-1, 1] * hole_dy/2)
        translate([x, y, ups_bot + pcb_t]) cylinder(d = 4.5, h = pogo_gap);
}

module pi_zero() {
    // SD card to the rear, camera connector to the front, header on the robot's left. The camera
    // cable leaves past the front edge and loops back over the Pi to the mast. (The other way
    // round the cable's stiff end did not fit between the Pi and the mast.)
    translate([stack_x, 0, pi_bot]) {
        color("green") translate([-pcb_l/2, -pcb_w/2, 0]) cube([pcb_l, pcb_w, pcb_t]);
        color([0.1, 0.1, 0.1]) translate([-25.5, hole_dy/2 - 2.5, pcb_t]) cube([51, 5, header_h]);
        color("silver") translate([-20, -pcb_w/2 - 1, pcb_t]) cube([45, 7, 3]);     // USB/HDMI row
        color("ivory") translate([pcb_l/2 - 4, -8.5, pcb_t]) cube([4, 17, 1.3]);     // CSI
        color("silver") translate([-pcb_l/2 - 2.5, -6, pcb_t]) cube([14, 12, 1.4]);  // SD card
    }
}

module camera() {
    lens_z = cam_h - cam_lens_top;
    cam_frame() translate([0, 0, cam_b0]) {
        color("green") translate([0, -cam_w/2, 0]) cube([cam_pcb_t, cam_w, cam_h]);
        color([0.1, 0.1, 0.1]) {
            translate([cam_pcb_t, -8, lens_z - 8]) cube([10, 16, 16]);             // lens holder
            translate([cam_pcb_t, 0, lens_z]) rotate([0, 90, 0])
                cylinder(d = 14, h = cam_depth - cam_back - cam_pcb_t);            // lens
        }
        color("silver") for (s = [-1, 1]) translate([-cam_back, s*7, lens_z - s*7])
            rotate([0, 90, 0]) cylinder(d = 3.5, h = cam_back);                    // holder screws
        color("ivory") translate([cam_pcb_t, -cam_conn[1]/2, 0]) cube(cam_conn);   // cable connector
    }
}

module hbridge_board() {
    color("firebrick") translate([chan_w/2 + wall + 1.5, -hbridge[1]/2, plate_top + 1])
        cube(hbridge);
}

module capacitor() {
    color("navy") translate([fw_x - fw_rib_w/2 - 2 - cap_d/2, -pcb_w/2 - cap_l/2, plate_top + cap_d/2])
        rotate([-90, 0, 0]) cylinder(d = cap_d, h = cap_l);
}

module pogo_pins() {           // on the dock, shown compressed against the nose
    color("gold") for (z = strip_zs) translate([nose_x, 0, z]) rotate([0, 90, 0])
        cylinder(d = pogo_d, h = pogo_len - (pogo_protrude - dock_standoff));
}
