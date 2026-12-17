// Microbot v1 - open this file. Pick what to show with `part`.
// Dimensions live in params.scad. build.py exports STLs, renders and runs the collision checks.

include <params.scad>
include <components.scad>
include <chassis.scad>
include <dock.scad>
include <test_piece.scad>

// assembly | robot | printed | exploded | base | deck | cam_mast | front_wheel | dock | test_piece
part = "assembly";
// for build.py: names of two solids to intersect (see solid())
check_a = "";
check_b = "";

module solid(name) {
    if (name == "base") base();
    if (name == "deck") deck();
    if (name == "cam_mast") cam_mast();
    if (name == "front_wheel") front_wheel();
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
    translate([0, 0, -explode]) color("darkorange") solid("front_wheel");
    translate([0, 0, explode]) {
        solid("motors"); solid("wheels"); solid("hbridge"); solid("capacitor");
    }
    translate([0, 0, 2*explode]) color("gold") solid("deck");
    translate([0, 0, 3*explode]) { solid("battery"); solid("ups"); solid("pi"); }
    translate([-1.5*explode, 0, 3*explode]) { color("tomato") solid("cam_mast"); solid("camera"); }
}

// The printed parts only, assembled (exact geometry, for a clean picture).
module printed() {
    color("orange") render(convexity = 8) solid("base");
    color("darkorange") render(convexity = 8) solid("front_wheel");
    color("gold") render(convexity = 8) solid("deck");
    color("tomato") render(convexity = 8) solid("cam_mast");
}

if (check_a != "") {
    intersection() { solid(check_a); solid(check_b); }
} else if (part == "assembly") {
    robot();
    color("slategray") solid("dock");
    pogo_pins();
} else if (part == "robot") robot();
else if (part == "printed") printed();
else if (part == "exploded") robot(18);
else if (part == "base") print_base();
else if (part == "deck") print_deck();
else if (part == "cam_mast") print_cam_mast();
else if (part == "front_wheel") print_front_wheel();
else if (part == "dock") dock();
else if (part == "test_piece") test_piece();
else if (part == "test_piece_guide") test_piece_guide();

echo(str("DIM overall width (track) = ", track_w));
echo(str("DIM overall length = ", nose_x - min(mast_x0, deck_rear, -wheel_d/2)));
echo(str("DIM overall height = ", mast_top));
echo(str("DIM ground clearance = ", plate_bot));
echo(str("DIM plate top / deck top / UPS underside / Pi top z = ", [plate_top, deck_top, ups_bot, pi_top]));
echo(str("DIM lens centre z = ", cam_lens_z));
echo(str("DIM charge strip centres z = ", strip_zs));
echo(str("DIM wheel to chassis gap = ", wheel_y0 - half_w));
echo(str("DIM chassis width between tyres / at the shoulders = ", [2*half_w, 2*shoulder_w]));
echo(str("DIM gap between motor end caps = ", motor_gap, ", between tab tips = ", tab_gap, ", tab tip to fin = ", (tab_gap - divider_t)/2));
echo(str("DIM motor length inside the wheel hub = ", motor_face_y - wheel_y0, ", supported by the cradle = ", half_w - motor_gap/2));
echo(str("DIM board edge to tyre = ", wheel_y0 - pcb_w/2));
echo(str("DIM rear deck screw: head sunk ", rear_sink, ", thread ", rear_engage, ", plastic under the head ", plate_t + chan_h - rear_sink - csk_h));
echo(str("DIM front axle length = ", 2*shoulder_w));
echo(str("DIM room beside the H-bridge between the tyres = ", half_w - hbridge[1]/2));
echo(str("DIM stack screw thread into standoff = ", stack_screw_l - deck_t - boss_h - pcb_t + stack_sink, ", head sunk ", stack_sink));
echo(str("DIM plate left under countersunk head = ", plate_t - csk_h));
echo(str("DIM dock pocket depth left behind pin tail = ", dock_block_t - (pogo_len - pogo_protrude)));
echo(str("DIM dock arm tip to tyre (docked) = ", dock_face_x - dock_arm_l - wheel_d/2));
echo(str("DIM dock funnel minus nose half width at taper start = ",
    dock_throat + (dock_face_x - taper_x) * dock_capture / dock_arm_l - shoulder_w));

// Rough balance check with guessed masses [g, x]. The weight has to sit between the two axles.
function sum(v, i = 0) = i >= len(v) ? 0 : v[i] + sum(v, i + 1);
masses = [[46, stack_x],                       // Pi + UPS board + battery
          [56, 0],                             // motors + wheels
          [24, mast_x1 + 6],                   // camera + mast
          [6, 20],                             // H-bridge + wiring
          [16, (deck_rear + nose_x)/2 + 3],    // base plate (nose-heavy)
          [8, (deck_rear + deck_front)/2],     // deck
          [5, fw_x],                           // front wheel
          [3, 40]];                            // capacitor + contact wiring
cg_x = sum([for (m = masses) m[0]*m[1]]) / sum([for (m = masses) m[0]]);
echo(str("DIM front wheel diameter = ", 2*fw_r, ", wheelbase = ", fw_x));
echo(str("DIM balance estimate: centre of gravity x = ", cg_x, ", share of weight on the front wheel = ", cg_x / fw_x));
echo(str("DIM front wheel top to UPS board = ", ups_bot - fw_z - fw_r));
echo(str("DIM plastic above the front axle hole = ", plate_top + fw_rib_h - fw_z - fw_axle_hole/2));
echo(str("DIM camera board bottom above the Pi header = ", cam_cz - cam_low - pi_top - header_h, ", mast width = ", mast_w));
echo(str("DIM room behind the camera board for its screw heads = ", cam_rib - cam_back));
echo(str("DIM camera slot: width for the PCB = ", cam_pcb_t + 2*slot_fit, ", lip over the top edge = ", slot_grip,
    ", free strip needed behind top/bottom edge = ", slot_back, ", mast to tyre = ", wheel_y0 - mast_w/2));
echo(str("DIM front wheel to H-bridge = ", fw_x - fw_r - (chan_w/2 + wall + 1.5 + hbridge[0])));
echo(str("DIM axle rib to nose wall start (side access for the axle) = ", taper_x - fw_x - fw_rib_w/2));
echo(str("DIM aiming fin tip below lens = ", cam_lens_z - fin_top_z, " at distance ", nose_x - cam_cx - cam_depth));
echo(str("DIM dock stripe spans z = ", [dock_block_h + 6, dock_h - 4], ", lens z = ", cam_lens_z));
