// Pi News. Educational ring, dimensions in mm. CC0-1.0.
outer=20; inner=8; height=6; $fn=64;
assert(outer>inner && inner>0 && height>0);
difference() {
    cylinder(h=height,d=outer);
    translate([0,0,-1]) cylinder(h=height+2,d=inner);
}
