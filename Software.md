# SILEX software

| What you want to do | Where to start |
|---|---|
| Run the Jetson software | [Setup, dependencies and gamepad controls](software/jetson/) |
| Reproduce the arm plan on a workstation | [NormaCore IK setup and example](software/jetson/planning/) |
| Inspect the recorded movement with no robot | [Offline replay](software/collection/) |
| Use the iPhone independently | [Go2 Direct](software/go2-direct/) |

## A mainland-China Go2 Air and an iPhone

[Get Go2 Direct for Scriptable](https://github.com/metrox-eth/silex/releases/download/v0.1.0-wip.2/Go2-Direct.scriptable) · [Read the source](software/go2-direct/) · [Website guide](https://www.showrobotics.ai/silex/build/#go2)

Our Go2 Air showed a region error in the iOS app. We paired it over Bluetooth using Unitree Go for Android in an Android environment on a Linux workstation. After pairing, the phone could connect directly to the robot over its Wi-Fi hotspot. The workstation stayed home.

Go2 Direct is an independent Scriptable app based on [Unitree UI](https://github.com/legion1581/unitree_ui/tree/870c21ac9e1c30d3aaff88987ecb02c64b702778). It uses the China account to load an **already paired** Go2. It cannot register a robot, remove another owner's binding or change the robot's region. Only use it with an account and robot you control. Other regions, serial formats and firmware versions are unverified.

> [!WARNING]
> Use the **bare robot** for this procedure. The printed SILEX assembly is still being verified. Keep the robot in sight on clear, level ground with people and pets away. Review the manufacturer’s instructions and make sure you know how to stop the robot independently of this app.

## 1. Pair once in Unitree Go

1. Start with the [official Unitree Go download](https://www.unitree.com/app/go2/). Use the app and account appropriate to your robot. Our workshop used an email-based Unitree China account.
2. On an Android device, enable Bluetooth and approve the app's nearby-device permissions. If using an Android environment on Linux, it must actually see the Bluetooth radio. A normal emulator without access to it cannot perform this step.
3. With the Go2 nearby, use the app's device list to add the Go2, verify its serial against the label and complete binding. Confirm it appears under your account. Obtain the robot's own hotspot name and credentials through the authorised setup.
4. Close Unitree Go and any other controller. If binding fails or ownership is unclear, stop and contact the seller or [Unitree](https://www.unitree.com/app/go2/). Go2 Direct needs the existing binding.

## 2. Load the profile while online

<p><img src="media/sign-in.png" width="260" alt="China account sign-in with a four-character selector"> <img src="media/paired.png" width="260" alt="Ready to connect with an example Go2 profile"></p>

1. Install [Scriptable](https://scriptable.app/) on your iPhone. Review the [standalone JavaScript](software/go2-direct/Go2-Direct.js) before entrusting it with your login.
2. Download the [Scriptable file](https://github.com/metrox-eth/silex/releases/download/v0.1.0-wip.2/Go2-Direct.scriptable) in Safari, open Downloads, then share it to Scriptable and import it. Alternatively place the [JavaScript file](https://github.com/metrox-eth/silex/releases/download/v0.1.0-wip.2/Go2-Direct.js) in your Scriptable folder. Use just one copy.
3. Run **Go2 Direct SILEX** in the app. Stay on an internet connection. Enter the email and password used for pairing and the last four characters of **your** serial number. Tap **Load my Go2**. The suffix selects a single paired Go2. The example shown here is fictitious.
4. Check the suffix on **Ready to connect**. The public build uses its own saved profile and recognises the B42D family used in this workshop. Zero or multiple matches stop setup.

The sign-in request goes to Unitree China. Scriptable stores the selected robot's serial and local access key in its Keychain. The script does not save your password. Treat the profile as sensitive. **Forget this profile** removes the app's profile and saved sequence after confirmation. It leaves the manufacturer binding and separately stored captures intact.

## 3. Connect locally

1. In iOS Settings, join your own Go2 hotspot. Stay on it if iOS reports no internet. Allow Local Network access for Scriptable.
2. Return to the app and tap **Connect locally**. The phone uses WebRTC on the robot network. Confirm **View only**, fresh video and current telemetry. A blank or stale view is a reason to stop.
3. Check **Status** at a standstill. **LiDAR** opens the map. Its display and the obstacle-avoidance indicator cannot guarantee a clear path.

![Go2 Direct landscape controls with simulated data](media/controls-demo.png)

*Interface demonstration with simulated telemetry. The SILEX backpack is not fitted.*

## 4. First control check

Rotate the iPhone to landscape. With the bare robot stationary, keep the 35% stick limit and hold **Enable** for one second, then release. Check a very small command at a time. Release the sticks and select **Stop walking**. Confirm the real robot is stationary.

The percentage limits stick commands. It is not a measured speed. A software stop depends on the link and cannot guarantee that an action already in progress will end. Avoid action sequences with the backpack. **Photo** and **Record** save local captures on supported devices. Close the connection and use **Captures** to export them.

| Symptom | What to check |
|---|---|
| Blank view | Close the view and choose **Try other view**. Run inside Scriptable. |
| No unique match | Check the account, suffix, paired list and supported serial family. Do not post the serial or keys. |
| Paired but local access unavailable | Confirm official setup and firmware support. Stop if the paired account supplies no usable local profile. |
| Unreachable | Check the Go2 hotspot, local network permission, competing controllers and the default AP address expected by this build. |
| Video freezes | Stop using the software controls, use the manufacturer’s safe stop procedure and recheck the connection before proceeding. |

The public build has passed simulated setup tests. Live credentials, a real iPhone and an equipped robot have not been used to validate this distribution.
