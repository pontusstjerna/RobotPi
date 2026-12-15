// Microbot v1 - all dimensions and tolerances (mm).
// Frame: X forward, Y left, Z up. Ground at z=0, wheel axle on the Y axis at x=0.
// "MEASURE" = taken from product pages / guessed, verify with calipers.

// ---------------- print / fit ----------------
$fn        = 48;
fit        = 0.15;   // clearance per side for parts that should seat snugly
wall       = 2.4;    // structural walls and plates (6 lines)
plate_t    = 2.4;    // base plate thickness
deck_t     = 2.4;    // deck thickness

// ---------------- screws ----------------
m25_clear  = 2.9;    // M2.5 clearance hole
m25_pilot  = 2.15;   // M2.5 self-tapping into PLA
m25_csk_d  = 5.0;    // countersink for M2.5 countersunk head (o4.6, 90 deg; Electrokit 41013914)
m2_pilot   = 1.8;    // M2 self-tapping (camera)

// ---------------- motor + wheel (Joy-It COM-Motor03, N20 type) ----------------
motor_w      = 12;    // MEASURE gearbox width (along X)
motor_h      = 10;    // MEASURE gearbox height (along Z)
motor_body_l = 24.6;  // MEASURE gearbox face to rear of can, excl. terminals
gearbox_l    = 10;    // ~40% of the body (dummy only)
shaft_d      = 3;
shaft_flat   = 2.5;   // MEASURE D-shaft, across the flat
shaft_l      = 9.3;
motor_gap    = 6;     // space between the two motor rears (terminals + wires)
motor_squeeze= 0.2;   // cradle is this much lower than the motor -> deck clamps it
wheel_d      = 44;    // product page says 43 and 44, using the larger
wheel_w      = 18;
wheel_gap    = 2.5;   // guess with margin: gearbox face to inner wheel face

// ---------------- Pi Zero 2 W + Waveshare UPS HAT (C) ----------------
pcb_l      = 65;
pcb_w      = 30;
pcb_t      = 1.6;
hole_dx    = 58;      // mounting hole pattern
hole_dy    = 23;
bat        = [40, 30, 8];  // 803040 cell, sits between the UPS board and the Pi
ups_under_clear = 3;  // MEASURE tallest part under the UPS board (= boss height)
pogo_gap   = 9;       // MEASURE standoff height between UPS board and Pi
header_h   = 8.5;     // pin header above the Pi
stack_x    = -6;      // stack centre relative to axle (negative = rearwards)
stack_screw_l      = 10;  // M2.5 countersunk, from below the deck into the HAT standoffs

// ---------------- camera module 3 ----------------
cam_w        = 25;
cam_h        = 24;
cam_depth    = 11.5;  // PCB back to lens front
cam_hole_dy  = 21;    // hole pattern, horizontal
cam_hole_dz  = 12.5;  // hole pattern, vertical
cam_hole_top = 2;     // upper hole row below the PCB top edge
cam_lens_top = 9.5;   // lens centre below the PCB top edge. MEASURE
cam_conn     = [2.7, 21, 5.5]; // FPC connector on the back, at the bottom edge

// ---------------- H-bridge / capacitor (dummies only) ----------------
hbridge    = [21, 24.7, 4];
cap_d      = 8;       // 470 uF electrolytic
cap_l      = 12;

// ---------------- chassis ----------------
corner_r     = 5;
pillar_d     = 6.5;   // deck screw pillars beside the motor cradle
pillar_y     = 22;
stop_h       = 3;     // rib between the motors (axial stop)
boss_d       = 7.5;   // stack bosses on the deck
cam_tab_t    = 2;     // camera bracket tab, clamped under the UPS board (front holes)
cam_plate_gap= 4.5;   // Pi front edge to camera bracket plate (FPC exits here)
cam_rib      = 3.5;   // stand-off ribs behind the camera PCB
cam_lift     = 1;     // camera PCB bottom edge above the tab
nose_guard   = 2;     // nose sticks out this far beyond the lens
nose_w       = 32;    // flat front width (contact strips live here)
nose_taper_l = 21;    // length of the tapered part
skid_d       = 8;
skid_front_x_inset = 10.5; // front skid behind the nose tip
skid_rear_clear    = 0.5;  // rear skid above ground (carries the weight)
skid_front_clear   = 1.5;  // front skid above ground (anti-tip only)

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
dock_arm_l   = 24;    // funnel length
dock_arm_t   = 3;
dock_slack   = 0.75;  // funnel throat wider than the nose, per side
dock_block_t = 19;    // deep enough to hide the pin tails + wires
dock_face_t  = 8;     // plastic the pins pass through
dock_wall_t  = 3;     // sight wall
dock_h       = 68;
mark_w       = 5;     // sight mark (recessed stripe, fill with a marker pen)

// =====================================================================
// derived - do not edit
// =====================================================================
axle_z    = wheel_d/2;
plate_top = axle_z - motor_h/2;
plate_bot = plate_top - plate_t;
chan_w    = motor_w + 2*fit;
chan_h    = motor_h - motor_squeeze;
deck_bot  = plate_top + chan_h;
deck_top  = deck_bot + deck_t;
half_w    = motor_gap/2 + motor_body_l;      // chassis half width = gearbox face
wheel_y0  = half_w + wheel_gap;              // inner wheel face
track_w   = 2*(wheel_y0 + wheel_w);          // overall width
pillar_x  = chan_w/2 + wall + pillar_d/2 - 1.2;

boss_h    = ups_under_clear;
ups_bot   = deck_top + boss_h;
pi_bot    = ups_bot + pcb_t + pogo_gap;
pi_top    = pi_bot + pcb_t;
boss_xs   = [stack_x - hole_dx/2, stack_x + hole_dx/2];
front_boss_x = boss_xs[1];
csk_h     = (m25_csk_d - m25_clear)/2;         // countersink depth

deck_rear = boss_xs[0] - boss_d/2 - 0.75;
deck_front= boss_xs[1] + boss_d/2 + 0.75;

cam_tab_z0   = ups_bot - cam_tab_t;
cam_plate_x0 = stack_x + pcb_l/2 + cam_plate_gap;
cam_plate_x1 = cam_plate_x0 + wall;
cam_pcb_x    = cam_plate_x1 + cam_rib;       // back face of the camera PCB
cam_bot_z    = ups_bot + cam_lift;
cam_top_z    = cam_bot_z + cam_h;
cam_hole_zs  = [cam_top_z - cam_hole_top, cam_top_z - cam_hole_top - cam_hole_dz];
cam_lens_z   = cam_top_z - cam_lens_top;
cam_front_x  = cam_pcb_x + cam_depth;
cam_bracket_w= hole_dy + boss_d;

nose_x    = cam_front_x + nose_guard;
taper_x   = nose_x - nose_taper_l;
strip_zs  = [plate_top + strip_lift + strip_w/2,
             plate_top + strip_lift + strip_w + strip_gap + strip_w/2];
nose_top  = strip_zs[1] + strip_w/2 + 1.5;
slit_y    = nose_w/2 - slit_inset;
skid_xs   = [deck_rear + skid_d/2, nose_x - skid_front_x_inset];

dock_face_x  = nose_x + dock_standoff;       // dock face in robot frame when docked
dock_throat  = nose_w/2 + dock_slack;
dock_mouth   = dock_throat + dock_capture;
dock_half_w  = dock_mouth + dock_arm_t + 1;
dock_block_h = nose_top + 2.5;
dock_arm_h   = cam_tab_z0 - 2;              // arms stay below the camera bracket
