# Rebuild the workshop plan offline

This is the SILEX V0.3 planner for the supervised paper pickup. It uses the [NormaCore IK implementation](https://github.com/norma-core/norma-core/tree/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/software/station/examples/elrobot-ik-api) and the [D455f bracket](../../../hardware/v0.3/depth/SILEX_D455f_R2.stl). Check out the full SILEX tree so the solver can find the bracket.

## Set up the planning environment

Run from `software/jetson` in a separate Python 3.12 environment. The workshop solved the geometry on a Mac. There is no arm, Wi-Fi or audio access in the planner. The clone below supplies the upstream assets and IK code at the tested revision. Use a new directory for the checkout.

```bash
python3.12 -m venv .plan-venv
source .plan-venv/bin/activate
python -m pip install numpy==2.3.5 scipy==1.18.1 placo==0.10.2 pin==3.8.0 grpcio-tools==1.86.1 Pillow
export NORMA="$HOME/silex-norma-core"
git clone https://github.com/norma-core/norma-core.git "$NORMA"
git -C "$NORMA" checkout --detach 78dd9f3774f16d0be0f5c7409943dbabc0d4096e
export ELROBOT_IK="$NORMA/software/station/examples/elrobot-ik-api/src"
export ELROBOT_MODEL="$NORMA/software/station/clients/station-viewer/public/devices/elrobot"
mkdir -p "$ELROBOT_IK/elrobot_ik/station/proto"
python -m grpc_tools.protoc -I"$NORMA/protobufs/drivers/st3215" \
    --python_out="$ELROBOT_IK/elrobot_ik/station/proto" \
    "$NORMA/protobufs/drivers/st3215/st3215.proto"
bash planning/reproduce.sh
```

The script makes a temporary working copy of [the example](../example/). It recomputes the approach, checks the rim, evaluates the wrist rotation and regenerates the two resumes. It compares `pick-plan.json`, `early_roll.json`, `carry6.json` and `rejoin6.json` with the recorded files. Inspect each stage’s log in the printed directory if solver versions or numerical rounding cause differences. The arm library writes the temporary URDF used by the collision checker. The source URDF stays untouched.

## How measurements became a trajectory

1. **Positioning.** [stance.py](../collection/navigation/stance.py) uses dimOS for a single diagonal approach. The original `minz/near-paper.json` was a manually reviewed input with `source` equal to the capture directory name, `paper_forward_left_up_mm` in camera-ground coordinates and `source_label.box` in RGB pixels. The [reference check](../collection/navigation/before_forward.py) compares the live view with that capture. The script retains the narrow operating range of this experiment.
2. **Target.** The paper was partly outside the close frame. [near_select.py](near_select.py) uses a reviewed image rectangle and five associated depth masks. [align_fold.py](align_fold.py) registers the earlier complete surface to the closer view, assuming that the paper stayed still. The example starts with that measured registration, without the private frames.
3. **Grasp.** [ridge_solve.py](ridge_solve.py) adjusts the approach from an earlier calibration and the visible ridge. [local_geometry.py](local_geometry.py) transforms the elevated arm into a ground frame and adds the depth camera and mount to the collision model. [verify_arc.py](verify_arc.py) checks the recorded side path. [prepare.py](prepare.py) combines the checked geometry with the approach. [early_roll.py](early_roll.py) compares the shoulder motion of the candidate routes.
4. **Carry and release.** [carry6_check.py](carry6_check.py) and [rejoin6.py](rejoin6.py) use the measured holds after the two pauses. The example’s basket geometry is specific to the blue bin. Remeasure the rim and the positions of all attached equipment for a different build.

## Live integration boundaries

The entry points below document the actual workshop phases. The public example is for numerical replay only. The robot-specific values in [control/references.json](../control/references.json), [jaw calibration](../collection/jaw/calibration.json), the wrist crop, arm limits and [transfer offsets](../collection/navigation/transfer.py) must match the physical setup before any live use.

In a Bash shell on the Jetson, run `source ./env.sh` from `software/jetson`. The operator supplies fresh scene files outside the checkout. Keep the base stationary and crouched for handling. Stop the gamepad listener before opening a separate bus owner.

| Entry point | Input and purpose |
|---|---|
| `collection/navigation/stance.py` | `SILEX_APPROACH_VIEW` points to the reviewed pre-move survey. `SILEX_APPROACH_LOG` is a new output directory. The attended mode moves the Go2. |
| `collection/navigation/paper_pick.py` | `SILEX_TRIAL` contains a `navigation/` plan folder and a sibling survey named by the plan. The latter needs `minz/reviewed.json` and a current `minz/front.jpg`. The approach checks the scene and the wrist view before pinching. |
| `collection/navigation/place6.py` | A scene-specific resume after the first hold, including `navigation/carry6.json` and `navigation/check-grip6/front.jpg`. |
| `collection/navigation/over6.py` | The second resume, using `navigation/hold-side6.json`, `navigation/rejoin6.json` and `navigation/check-side6/front.jpg`. |

The resume scripts describe two particular stops. They are not a sequence to run automatically. A new run may have neither stop, a different arm state, a different camera image or a different object. The program has no unattended collection mode.
