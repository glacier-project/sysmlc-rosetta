package Functions {
    private import ScalarValues::*;
    private import NumericalFunctions::*;
    private import TrigFunctions::*;
    private import RealFunctions::*;

    state def Machine {
        attribute x : Real := -2.0;
        entry;
            then idle;
        state idle;
        state running;
        transition first idle if abs(x) > 1.0 and cos(x) < 1.0 then running;
    }

    state def MachineUnsupported {
        attribute x : Real := 4.0;
        entry;
            then idle;
        state idle;
        state running;
        transition first idle if sqrt(x) > 1.0 then running;
    }

    package Config { attribute count : Integer default 77; }
    calc def twice { in x : Integer; return : Integer = 2*x; }

    state def QualifiedGuard {
        attribute count : Integer := 3;
        entry; then idle;
        state idle;
        state passed;
        transition first idle if twice(Config::count) == 6 then passed;
    }

    state def QualifiedInitializer {
        attribute count : Integer := 3;
        attribute result : Integer := twice(Config::count);
        entry; then idle;
        state idle;
    }
}
