// Microbot v1 - all dimensions and tolerances (mm).
// Frame: X forward, Y left, Z up. Ground at z=0, drive axle on the Y axis at x=0.
// Tractor layout: drive wheels at the rear, camera mast between them, Pi stack in the
// middle, one smaller free-rolling wheel in the nose.
// "MEASURE" = taken from product pages / guessed, verify with calipers.

// ---------------- print / fit ----------------
$fn        = 48;
fit        = 0.15;   // clearance per side for parts that should seat snugly
wall       = 2.4;    // structural walls and plates (6 lines)
plate_t    = 2.4;    // base plate thickness
deck_t     = 2.4;    // deck thickness

// ---------------- screws ----------------
m25_clear  = 3.1;    // M2.5 clearance hole (2.9 printed too tight)
m25_pilot  = 2.35;   // M2.5 machine screw cutting its own thread in PLA (2.15 printed too tight)
lead_d     = 3.2;    // lead-in cone at the mouth of every threaded hole (the screws have flat tips)
lead_h     = 1.2;
m25_csk_d  = 5.0;    // countersink for M2.5 countersunk head (o4.6, 90 deg; Electrokit 41013914)
m2_pilot   = 1.8;    // M2 self-tapping (camera)

// ---------------- motor + wheel (Joy-It COM-Motor03, N20 type) ----------------
motor_w      = 12;    // measured, gearbox width (along X)
motor_h      = 10;    // measured, gearbox height (along Z)
motor_body_l = 24.6;  // MEASURE gearbox face to rear of can, excl. terminals
gearbox_l    = 10;    // ~40% of the body (dummy only)
shaft_d      = 3;
shaft_flat   = 2.5;   // MEASURE D-shaft, across the flat
shaft_l      = 9.3;
motor_exposed= 20;    // measured: inner wheel face to the tips of the solder tabs (the hub swallows the rest)
tab_l        = 2;     // estimate: solder tabs beyond the motor's end cap (sets the stop rib width)
tab_gap      = 2;     // between the tab tips of the two motors
divider_t    = 0.8;   // thin fin between the two motors so their tabs cannot touch (0 = none)
motor_squeeze= 0.2;   // cradle is this much lower than the motor -> deck clamps it
motor_fit    = 0.05;  // clearance per side between the motor and the cradle walls (0.15 was loose;
                      // a drop of glue is the backup against sliding out)
wheel_d      = 43;    // measured
wheel_w      = 18;
wheel_gap    = 1.5;   // chassis edge to inner wheel face

// ---------------- Pi Zero 2 W + Waveshare UPS HAT (C) ----------------
pcb_l      = 65;
pcb_w      = 30;
pcb_t      = 1.6;
hole_dx    = 58;      // mounting hole pattern
hole_dy    = 23;
bat        = [40, 30, 8];  // 803040 cell, sits between the UPS board and the Pi
stack_lift = 6;       // UPS board underside above the deck (= boss height). Set by the front wheel,
                      // which tucks under the board. MEASURE: nothing under the board may be taller.
pogo_gap   = 9;       // MEASURE standoff height between UPS board and Pi
header_h   = 8.5;     // pin header above the Pi
stack_x    = 17.5;    // stack centre ahead of the drive axle (weight sits between the axles)
stack_screw_l      = 10;  // M2.5 countersunk, from below the deck into the HAT standoffs
stack_engage       = 1.0; // thread depth into the standoff. 3 and 1.5 both bottomed out: the standoffs have only about 1.3 free

// ---------------- camera (Waveshare OV5647 board with M12 lens, Electrokit 41036478) ----------------
cam_w        = 32;    // measured
cam_h        = 32;    // measured
cam_pcb_t    = 1.0;   // measured, approx
cam_depth    = 29;    // measured: screw heads on the back to the front of the lens
cam_back     = 2;     // estimate: how far those screw heads stick out behind the PCB
cam_hole_dy  = 28;    // measured: hole pattern, horizontal
cam_hole_dz  = 28;    // hole pattern, vertical (assumed square)
cam_hole_top = 2;     // upper hole row below the PCB top edge
cam_lens_top = 16;    // lens centre below the PCB top edge (assumed centred)
cam_conn     = [2.7, 21, 5.5]; // cable connector, ASSUMED on the lens side at the bottom edge

// ---------------- H-bridge / capacitor (dummies only) ----------------
hbridge    = [21, 24.7, 4];
cap_d      = 8;       // 470 uF electrolytic
cap_l      = 12;

// ---------------- chassis ----------------
corner_r     = 5;
shoulder_w   = 24;    // chassis half width ahead of the tyres (between the tyres it is half_w)
shoulder_gap = 2.5;   // tyre front to where the chassis widens
pillar_d     = 6.5;   // front deck screws: pillars on the shoulders, screws from above
pillar_fx    = 31.5;
pillar_fy    = 20;
rear_pillar_d= 8;     // rear deck screw: one pillar behind the cradle, screw from below, head deep inside
rear_post_d  = 6;     // post on the deck that the rear screw threads into (sits under the mast tab)
wire_slot    = [10, 5];  // slots in the deck shoulders, Pi header wires down to the H-bridge
wire_slot_x  = 41.5;
stop_h       = 3;     // rib between the motors (axial stop)
boss_d       = 7.5;   // stack bosses on the deck
cam_tab_t    = 2;     // camera mast tab, clamped under the UPS board (rear holes)
cam_plate_gap= 4;     // Pi rear edge (SD card end) to the mast. The card sticks out about 2.5 into this gap
cam_rib      = 4.5;   // gap between the mast and the back of the camera PCB (room for its screw heads)
// camera slot: the board slides in sideways from the robot's left, no screws
slot_fit     = 0.35;  // clearance per side on the PCB thickness
slot_grip    = 2;     // front lip over the board's top edge
slot_lip_t   = 1.6;
slot_back    = 5;     // back rest behind the top and bottom edges
slot_lift    = 0.6;   // free height above the board, to lift it over the latch
slot_roof    = 1.6;
slot_floor   = 2;     // ledge under the board's bottom edge
slot_end_t   = 1.6;   // closed end on the robot's right
slot_corner  = 3.5;   // pocket that holds the board's bottom corner at the closed end (clear of the connector)
latch_h      = 0.4;   // bump the board drops behind (must be < slot_lift)
latch_play   = 0.5;   // sideways play of the board in the slot
cam_tilt     = 0;     // camera looks this many degrees down (0 = level; the aiming fin is the guide)
cam_over     = 1.5;   // camera PCB bottom edge above the Pi header pins
mast_t       = 3;
nose_w       = 32;    // flat front width (contact strips live here)
nose_taper_l = 17;    // length of the tapered part
nose_chin    = 1.5;   // chamfer under the nose tip
fin_top_z    = 64;    // aiming fin tip above the floor. Deliberately tall: trim it with a knife once you see the picture
fin_base_w   = 14;
fin_tip_w    = 3;

// ---------------- front wheel (printed, free rolling) ----------------
fw_x         = 49.5;  // ahead of the drive axle = wheelbase
fw_w         = 8;
fw_crown     = 1.5;   // chamfered tread edges, so it slides sideways in turns
fw_gap_r     = 1.5;   // clearance around the tread
fw_gap_side  = 0.75;  // clearance beside the wheel
fw_d         = 33.2;  // front wheel diameter (kept, so the wheel already printed still fits)
fw_axle_hole = 2.1;   // axle = a 48 mm piece of 1.75 mm filament pushed in from the side
fw_bore      = 2.4;   // wheel spins freely on the axle
fw_rib_w     = 6;     // rib across the base plate that carries the axle
fw_rib_h     = 2.2;

// ---------------- charge contacts ----------------
strip_w    = 5;       // copper tape 5 mm (Electrokit 41023382)
strip_t    = 0.07;
slit_w     = 0.8;     // slit the tape end is threaded through
strip_gap  = 3;       // vertical gap between the two strips
strip_lift = 0.6;     // lower strip above the plate top
groove_d   = 0.4;     // strips sit in shallow grooves
slit_inset = 3;       // slit position in from the flat-front ends

// ---------------- dock ----------------
pogo_d       = 1.0;   // pogo pin o1.5x16 spear head (Electrokit 41013707): barrel
pogo_len     = 16.5;  // uncompressed
pogo_travel  = 2.5;
pogo_hole_d  = 1.3;   // printed horizontally, glue the barrel in
pogo_protrude= 2;     // tip beyond the dock face, uncompressed (< pogo_travel)
dock_standoff= 0.5;   // nominal nose-to-face gap when docked
dock_capture = 15;    // +/- lateral capture of the funnel
dock_arm_l   = 22;    // funnel length
dock_arm_t   = 3;
dock_slack   = 0.75;  // funnel throat wider than the nose, per side
dock_block_t = 19;    // deep enough to hide the pin tails + wires
dock_face_t  = 8;     // plastic the pins pass through
dock_wall_t  = 3;     // sight wall
dock_h       = 86;    // sight stripe has to reach the lens height
mark_w       = 5;     // sight mark (recessed stripe, fill with a marker pen)

// =====================================================================
// derived - do not edit
// =====================================================================
axle_z    = wheel_d/2;
plate_top = axle_z - motor_h/2;
plate_bot = plate_top - plate_t;
chan_w    = motor_w + 2*motor_fit;
chan_h    = motor_h - motor_squeeze;
deck_bot  = plate_top + chan_h;
deck_top  = deck_bot + deck_t;
motor_gap = tab_gap + 2*tab_l;               // between the two motor end caps
motor_face_y = motor_gap/2 + motor_body_l;   // gearbox face, hidden inside the wheel hub
wheel_y0  = tab_gap/2 + motor_exposed;       // inner wheel face
half_w    = wheel_y0 - wheel_gap;            // chassis half width between the tyres
track_w   = 2*(wheel_y0 + wheel_w);          // overall width
shoulder_x0 = wheel_d/2 + shoulder_gap;      // chassis starts to widen here
shoulder_x1 = shoulder_x0 + shoulder_w - half_w;
rear_px   = -(chan_w/2 + wall + rear_pillar_d/2 - 1.2);

boss_h    = stack_lift;
ups_bot   = deck_top + boss_h;
pi_bot    = ups_bot + pcb_t + pogo_gap;
pi_top    = pi_bot + pcb_t;
boss_xs   = [stack_x - hole_dx/2, stack_x + hole_dx/2];
rear_boss_x  = boss_xs[0];
csk_h     = (m25_csk_d - m25_clear)/2;         // countersink depth
stack_sink= max(0, deck_t + boss_h + pcb_t + stack_engage - stack_screw_l);  // stack screw heads sit this deep

deck_rear = min(boss_xs[0] - boss_d/2 - 0.75, rear_px - rear_pillar_d/2 - 0.75);   // also the base rear edge
rear_post_h = boss_h - cam_tab_t - 0.2;                       // fills the gap up to the mast tab
rear_engage = deck_t + rear_post_h - 0.4;                     // thread length of the rear deck screw
rear_sink   = plate_t + chan_h + rear_engage - stack_screw_l; // its head sits this deep in the base
deck_front= boss_xs[1] + boss_d/2 + 0.75;

cam_tab_z0   = ups_bot - cam_tab_t;
mast_x1      = stack_x - pcb_l/2 - cam_plate_gap;   // mast front face
mast_x0      = mast_x1 - mast_t;                     // mast back face = rearmost point
mast_w       = cam_w + 2*(slot_fit + slot_end_t);
// camera frame: origin on the PCB back face at the lower hole row, +x = viewing direction
cam_low      = cam_h - cam_hole_top - cam_hole_dz;   // lower hole row above the PCB bottom edge
cam_cx       = mast_x1 + cam_rib;
cam_cz       = pi_top + header_h + cam_over + cam_low;
cam_b0       = -cam_low;                             // board bottom edge in the camera frame
cam_b1       = cam_b0 + cam_h;                       // board top edge
slot_top     = cam_b1 + slot_lift + slot_roof;       // top of the mast in the camera frame
slot_x1      = cam_pcb_t + slot_fit + slot_lip_t;    // front of the lip
mast_top     = cam_cz + slot_top;
cam_lens_z   = cam_cz + (cam_h - cam_lens_top - cam_low) * cos(cam_tilt);

fw_r      = fw_d/2;
fw_z      = fw_r;                              // front axle height: the wheel rests on the floor
nose_x    = fw_x + fw_r + fw_gap_r + wall + 0.5;
taper_x   = nose_x - nose_taper_l;            // must stay ahead of the axle rib (side access)
strip_zs  = [plate_top + strip_lift + strip_w/2,
             plate_top + strip_lift + strip_w + strip_gap + strip_w/2];
nose_top  = strip_zs[1] + strip_w/2 + 1.5;
slit_y    = nose_w/2 - slit_inset;

dock_face_x  = nose_x + dock_standoff;       // dock face in robot frame when docked
dock_throat  = nose_w/2 + dock_slack;
dock_mouth   = dock_throat + dock_capture;
dock_half_w  = dock_mouth + dock_arm_t + 1;
dock_block_h = nose_top + 2.5;
dock_arm_h   = dock_block_h;
