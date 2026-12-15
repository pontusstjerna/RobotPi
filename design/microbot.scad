// Microbot v1 - open this file. Pick what to show with `part`.
// Dimensions live in params.scad. build.py exports STLs, renders and runs the collision checks.

include <params.scad>
include <components.scad>
include <chassis.scad>
include <dock.scad>
include <test_piece.scad>

// assembly | robot | exploded | base | deck | cam_bracket | skid_rear | skid_front | dock | test_piece
part = "assembly";
// for build.py: names of two solids to intersect (see solid())
check_a = "";
check_b = "";

module solid(name) {
    if (name == "base") base();
    if (name == "deck") deck();
    if (name == "cam_bracket") cam_bracket();
    if (name == "skid_rear") skid(0);
    if (name == "skid_front") skid(1);
    if (name == "dock") translate([dock_face_x, 0, 0]) dock();
    if (name == "motors") { motor(1); motor(-1); }
    if (name == "wheels") { wheel(1); wheel(-1); }
    if (name == "battery") battery();
    if (name == "ups") ups_board();
    if (name == "pi") pi_zero();
    if (name == "camera") camera();
    if (name == "hbridge") hbridge_board();
    if (name == "capacitor") capacitor();
}

module robot(explode = 0) {
    color("orange") solid("base");
    color("orange") { solid("skid_rear"); solid("skid_front"); }
    translate([0, 0, explode]) {
        solid("motors"); solid("wheels"); solid("hbridge"); solid("capacitor");
    }
    translate([0, 0, 2*explode]) color("gold") solid("deck");
    translate([0, 0, 3*explode]) { solid("battery"); solid("ups"); solid("pi"); }
    translate([1.5*explode, 0, 3*explode]) { color("tomato") solid("cam_bracket"); solid("camera"); }
}

if (check_a != "") {
    intersection() { solid(check_a); solid(check_b); }
} else if (part == "assembly") {
    robot();
    color("slategray") solid("dock");
    pogo_pins();
} else if (part == "robot") robot();
else if (part == "exploded") robot(18);
else if (part == "base") print_base();
else if (part == "deck") print_deck();
else if (part == "cam_bracket") print_cam_bracket();
else if (part == "skid_rear") print_skid(0);
else if (part == "skid_front") print_skid(1);
else if (part == "dock") dock();
else if (part == "test_piece") test_piece();
else if (part == "test_piece_guide") test_piece_guide();

echo(str("DIM overall width (track) = ", track_w));
echo(str("DIM overall length = ", nose_x - deck_rear));
echo(str("DIM overall height = ", cam_top_z + 0.5));
echo(str("DIM ground clearance = ", plate_bot));
echo(str("DIM plate top / deck top / UPS underside / Pi top z = ", [plate_top, deck_top, ups_bot, pi_top]));
echo(str("DIM lens centre z = ", cam_lens_z));
echo(str("DIM charge strip centres z = ", strip_zs));
echo(str("DIM wheel to chassis gap = ", wheel_y0 - half_w));
echo(str("DIM lens behind nose = ", nose_x - cam_front_x));
echo(str("DIM stack screw thread into standoff = ", stack_screw_l - deck_t - boss_h - pcb_t));
echo(str("DIM plate left under countersunk head = ", plate_t - csk_h));
echo(str("DIM dock arm top below camera bracket = ", cam_tab_z0 - dock_arm_h));
echo(str("DIM dock pocket depth left behind pin tail = ", dock_block_t - (pogo_len - pogo_protrude)));
echo(str("DIM dock arm tip to tyre (docked) = ", dock_face_x - dock_arm_l - wheel_d/2));
echo(str("DIM dock funnel minus nose half width at taper start = ",
    dock_throat + (dock_face_x - taper_x) * dock_capture / dock_arm_l - half_w));
