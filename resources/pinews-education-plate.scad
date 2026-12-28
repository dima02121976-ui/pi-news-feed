// Pi News. Educational plate, dimensions in mm. CC0-1.0.
width=40; depth=24; thickness=3; hole_d=4; inset=6; $fn=64;
assert(width>2*inset && depth>hole_d && thickness>0 && inset>hole_d/2);
difference() {
    cube([width,depth,thickness]);
    for (x=[inset,width-inset])
        translate([x,depth/2,-1]) cylinder(h=thickness+2,d=hole_d);
}
