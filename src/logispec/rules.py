from logispec.elements import Beam, Cutout


def rule1(e:Beam, cutout:Cutout):
    b = e._shape.bounds()

    (b.min_x - cutout._shape.bounds().min_x) >= 117.5