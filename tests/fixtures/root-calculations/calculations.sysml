package RootCalculations {
    private import ScalarValues::*;
    private import SI::s;
    private import NativeCalculations::*;

    state def Machine {
        in attribute inputValue : Integer default 7;
        attribute initialResult : Integer := affine(inputValue);
        attribute doubledResult : Integer := twice(initialResult);
        assert constraint ordered { initialResult < doubledResult }
        attribute constantResult : Integer = factorial(4);
        attribute operand : Integer := 3;
        attribute entryResult : Integer := 0;
        attribute exitResult : Integer := 0;
        attribute namedResult : Integer := 0;
        attribute effectResult : Integer := 0;
        calc current : affine { in x = operand; return y; }
        entry; then setup;
        state setup {
            entry assign entryResult := affine(inputValue);
            do assign operand := 5;
            exit assign exitResult := current.y;
        }
        transition first setup accept after twice(operand) [s]
            if choose(true, operand) == 11
            do assign namedResult := digits(y = 2, x = operand) then waiting;
        state waiting { entry assign operand := 8; }
        transition first waiting accept at moment(5)
            if affine(operand) == 17 then checking;
        state checking;
        transition first checking accept when passes(operand - 8)
            do assign effectResult := choose(true, operand) then passed;
        state passed;
    }

    state def CheckedProjection {
        attribute n : Integer := 3;
        calc current : twice { in x = n; return y; }
        assert constraint belowLimit { current.y < 10 }
        entry; then waiting;
        state waiting;
        state changed;
        transition first waiting accept after 1 [s] do assign n := 7 then changed;
    }
}
