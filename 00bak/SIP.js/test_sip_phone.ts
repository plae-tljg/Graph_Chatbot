/* eslint-disable @typescript-eslint/no-use-before-define */
/* eslint-disable no-console */
import { SimpleUser, SimpleUserDelegate, SimpleUserOptions } from "../lib/platform/web/index.js";
import { getAudio, getButton, getButtons, getInput, getSpan } from "./demo-utils.js";

const serverSpan = getSpan("server");
const targetSpan = getSpan("target");
const connectButton = getButton("connect");
const callButton = getButton("call");
const hangupButton = getButton("hangup");
const disconnectButton = getButton("disconnect");
const audioElement = getAudio("remoteAudio");
const keypad = getButtons("keypad");
const dtmfSpan = getSpan("dtmf");
const holdCheckbox = getInput("hold");
const muteCheckbox = getInput("mute");
const targetExtensionElement = document.getElementById("targetExtensionInput");
const targetExtensionInput = targetExtensionElement instanceof HTMLInputElement ? targetExtensionElement : null;

type DemoConfig = {
  sipServerIp: string;
  sipWebSocketPort: number;
  sipExtension: string;
  sipPassword: string;
  targetExtension: string;
  secureWebSocket?: boolean;
  webSocketPath?: string;
};

const defaultConfig: DemoConfig = {
  sipServerIp: "192.168.8.108",
  sipWebSocketPort: 8088,
  sipExtension: "3000",
  sipPassword: "password",
  targetExtension: "6003",
  secureWebSocket: false,
  webSocketPath: "ws"
};

void bootstrap();

async function bootstrap(): Promise<void> {
  try {
    const config = await loadConfig();
    initializeDemo(config);
  } catch (error) {
    console.error("[SIP.js Demo] failed to bootstrap", error);
    alert("Failed to load config.json. Please ensure the file exists next to the HTML demo.");
  }
}

async function loadConfig(): Promise<DemoConfig> {
  try {
    const response = await fetch("./config.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status} while fetching config.json`);
    }
    const userConfig = (await response.json()) as Partial<DemoConfig>;
    return { ...defaultConfig, ...userConfig };
  } catch (error) {
    console.warn("[SIP.js Demo] Unable to load config.json, falling back to defaults.", error);
    return defaultConfig;
  }
}

function initializeDemo(config: DemoConfig): void {
  const protocol = config.secureWebSocket ? "wss" : "ws";
  const path = (config.webSocketPath ?? "ws").replace(/^\//, "");
  const webSocketServer = `${protocol}://${config.sipServerIp}:${config.sipWebSocketPort}/${path}`;
  const registeredAor = `sip:${config.sipExtension}@${config.sipServerIp}`;
  let currentTargetExtension = config.targetExtension;
  const getTargetUri = (): string => `sip:${currentTargetExtension}@${config.sipServerIp}`;
  const syncTargetDisplay = (): void => {
    targetSpan.innerHTML = getTargetUri();
  };
  const displayName = `SIP.js Demo (${config.sipExtension})`;

  serverSpan.innerHTML = webSocketServer;
  syncTargetDisplay();

  if (targetExtensionInput) {
    targetExtensionInput.value = config.targetExtension;
    targetExtensionInput.addEventListener("input", () => {
      const sanitized = targetExtensionInput.value.trim();
      currentTargetExtension = sanitized.length ? sanitized : config.targetExtension;
      syncTargetDisplay();
    });
  }

  const simpleUserDelegate: SimpleUserDelegate = {
    onCallCreated: (): void => {
      console.log(`[${displayName}] Call created`);
      callButton.disabled = true;
      hangupButton.disabled = false;
      keypadDisabled(true);
      holdCheckboxDisabled(true);
      muteCheckboxDisabled(true);
    },
    onCallAnswered: (): void => {
      console.log(`[${displayName}] Call answered`);
      keypadDisabled(false);
      holdCheckboxDisabled(false);
      muteCheckboxDisabled(false);
    },
    onCallHangup: (): void => {
      console.log(`[${displayName}] Call hangup`);
      callButton.disabled = false;
      hangupButton.disabled = true;
      keypadDisabled(true);
      holdCheckboxDisabled(true);
      muteCheckboxDisabled(true);
    },
    onCallHold: (held: boolean): void => {
      console.log(`[${displayName}] Call hold ${held}`);
      holdCheckbox.checked = held;
    }
  };

  const simpleUserOptions: SimpleUserOptions = {
    aor: registeredAor,
    delegate: simpleUserDelegate,
    media: {
      remote: {
        audio: audioElement
      }
    },
    userAgentOptions: {
      // logLevel: "debug",
      displayName,
      authorizationUsername: config.sipExtension,
      authorizationPassword: config.sipPassword
    }
  };

  const simpleUser = new SimpleUser(webSocketServer, simpleUserOptions);

  connectButton.addEventListener("click", () => {
    connectButton.disabled = true;
    disconnectButton.disabled = true;
    callButton.disabled = true;
    hangupButton.disabled = true;
    simpleUser
      .connect()
      .then(() => {
        connectButton.disabled = true;
        disconnectButton.disabled = false;
        callButton.disabled = false;
        hangupButton.disabled = true;
      })
      .catch((error: Error) => {
        connectButton.disabled = false;
        console.error(`[${simpleUser.id}] failed to connect`);
        console.error(error);
        alert("Failed to connect.\n" + error);
      });
  });

  callButton.addEventListener("click", () => {
    callButton.disabled = true;
    hangupButton.disabled = true;
    simpleUser
      .call(getTargetUri(), {
        inviteWithoutSdp: false
      })
      .catch((error: Error) => {
        console.error(`[${simpleUser.id}] failed to place call`);
        console.error(error);
        alert("Failed to place call.\n" + error);
      });
  });

  hangupButton.addEventListener("click", () => {
    callButton.disabled = true;
    hangupButton.disabled = true;
    simpleUser.hangup().catch((error: Error) => {
      console.error(`[${simpleUser.id}] failed to hangup call`);
      console.error(error);
      alert("Failed to hangup call.\n" + error);
    });
  });

  disconnectButton.addEventListener("click", () => {
    connectButton.disabled = true;
    disconnectButton.disabled = true;
    callButton.disabled = true;
    hangupButton.disabled = true;
    simpleUser
      .disconnect()
      .then(() => {
        connectButton.disabled = false;
        disconnectButton.disabled = true;
        callButton.disabled = true;
        hangupButton.disabled = true;
      })
      .catch((error: Error) => {
        console.error(`[${simpleUser.id}] failed to disconnect`);
        console.error(error);
        alert("Failed to disconnect.\n" + error);
      });
  });

  keypad.forEach((button) => {
    button.addEventListener("click", () => {
      const tone = button.textContent;
      if (tone) {
        simpleUser.sendDTMF(tone).then(() => {
          dtmfSpan.innerHTML += tone;
        });
      }
    });
  });

  holdCheckbox.addEventListener("change", () => {
    if (holdCheckbox.checked) {
      simpleUser.hold().catch((error: Error) => {
        holdCheckbox.checked = false;
        console.error(`[${simpleUser.id}] failed to hold call`);
        console.error(error);
        alert("Failed to hold call.\n" + error);
      });
    } else {
      simpleUser.unhold().catch((error: Error) => {
        holdCheckbox.checked = true;
        console.error(`[${simpleUser.id}] failed to unhold call`);
        console.error(error);
        alert("Failed to unhold call.\n" + error);
      });
    }
  });

  muteCheckbox.addEventListener("change", () => {
    if (muteCheckbox.checked) {
      simpleUser.mute();
      if (simpleUser.isMuted() === false) {
        muteCheckbox.checked = false;
        console.error(`[${simpleUser.id}] failed to mute call`);
        alert("Failed to mute call.\n");
      }
    } else {
      simpleUser.unmute();
      if (simpleUser.isMuted() === true) {
        muteCheckbox.checked = true;
        console.error(`[${simpleUser.id}] failed to unmute call`);
        alert("Failed to unmute call.\n");
      }
    }
  });

  connectButton.disabled = false;
}

// Keypad helper function
const keypadDisabled = (disabled: boolean): void => {
  keypad.forEach((button) => (button.disabled = disabled));
  dtmfSpan.innerHTML = "";
};

// Hold helper function
const holdCheckboxDisabled = (disabled: boolean): void => {
  holdCheckbox.checked = false;
  holdCheckbox.disabled = disabled;
};

// Mute helper function
const muteCheckboxDisabled = (disabled: boolean): void => {
  muteCheckbox.checked = false;
  muteCheckbox.disabled = disabled;
};
