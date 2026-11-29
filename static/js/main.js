/**
 * RiceCare AI - Interactive Frontend Controller
 * Features: Image Preview, Drag & Drop, Camera Capture, Text-to-Speech (TTS), Theme & Language switching
 */

document.addEventListener("DOMContentLoaded", () => {
    // -------------------------------------------------------------
    // Animate Confidence Progress Bars
    // -------------------------------------------------------------
    document.querySelectorAll(".progress-bar[data-confidence]").forEach(bar => {
        const val = parseFloat(bar.getAttribute("data-confidence"));
        if (!isNaN(val)) {
            // Animate smoothly to percentage
            setTimeout(() => {
                bar.style.width = Math.min(Math.max(val, 0), 100) + "%";
            }, 100);
        }
    });

    // -------------------------------------------------------------
    // 1. Theme Management (Light / Dark)
    // -------------------------------------------------------------
    const themeToggleBtn = document.getElementById("themeToggleBtn");
    const currentTheme = localStorage.getItem("ricecare_theme") || document.documentElement.getAttribute("data-theme") || "light";
    setTheme(currentTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", () => {
            const activeTheme = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
            setTheme(activeTheme);

            // Persist to server if logged in
            fetch("/api/set-preference", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ theme: activeTheme })
            }).catch(() => { });
        });
    }

    function setTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        localStorage.setItem("ricecare_theme", theme);
        if (themeToggleBtn) {
            themeToggleBtn.innerHTML = theme === "dark" ? "☀️" : "🌙";
            themeToggleBtn.setAttribute("title", theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode");
        }
    }

    // -------------------------------------------------------------
    // 2. Image Upload Preview & Drag and Drop
    // -------------------------------------------------------------
    const dropZone = document.getElementById("dropZone");
    const imageInput = document.getElementById("imageInput");
    const previewContainer = document.getElementById("previewContainer");
    const previewImg = document.getElementById("previewImg");
    const removeImgBtn = document.getElementById("removeImgBtn");
    const submitBtn = document.getElementById("submitBtn");

    if (dropZone && imageInput) {
        dropZone.addEventListener("click", (e) => {
            if (e.target !== removeImgBtn) {
                imageInput.click();
            }
        });

        imageInput.addEventListener("change", () => {
            if (imageInput.files && imageInput.files[0]) {
                displayPreview(imageInput.files[0]);
            }
        });

        ["dragenter", "dragover"].forEach(event => {
            dropZone.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.add("dragover");
            });
        });

        ["dragleave", "drop"].forEach(event => {
            dropZone.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.remove("dragover");
            });
        });

        dropZone.addEventListener("drop", (e) => {
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                imageInput.files = e.dataTransfer.files;
                displayPreview(e.dataTransfer.files[0]);
            }
        });
    }

    function displayPreview(file) {
        if (!file.type.startsWith("image/")) {
            alert("Please select a valid image file (JPG, PNG, WEBP).");
            return;
        }
        const reader = new FileReader();
        reader.onload = (e) => {
            if (previewImg && previewContainer) {
                previewImg.src = e.target.result;
                previewContainer.style.display = "block";
                if (submitBtn) submitBtn.disabled = false;
            }
        };
        reader.readAsDataURL(file);
    }

    if (removeImgBtn && imageInput && previewContainer) {
        removeImgBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            imageInput.value = "";
            previewContainer.style.display = "none";
            if (previewImg) previewImg.src = "";
            if (submitBtn) submitBtn.disabled = true;
        });
    }

    // -------------------------------------------------------------
    // 3. Camera Capture Module
    // -------------------------------------------------------------
    const openCameraBtn = document.getElementById("openCameraBtn");
    const cameraModal = document.getElementById("cameraModal");
    const cameraVideo = document.getElementById("cameraVideo");
    const capturePhotoBtn = document.getElementById("capturePhotoBtn");
    const closeCameraBtn = document.getElementById("closeCameraBtn");
    let stream = null;

    if (openCameraBtn && cameraModal && cameraVideo) {
        openCameraBtn.addEventListener("click", async () => {
            try {
                stream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: "environment" }
                });
                cameraVideo.srcObject = stream;
                cameraModal.style.display = "block";
            } catch (err) {
                alert("Camera access was denied or not supported on this device.");
            }
        });

        if (capturePhotoBtn) {
            capturePhotoBtn.addEventListener("click", () => {
                const canvas = document.createElement("canvas");
                canvas.width = cameraVideo.videoWidth || 640;
                canvas.height = cameraVideo.videoHeight || 480;
                const ctx = canvas.getContext("2d");
                ctx.drawImage(cameraVideo, 0, 0, canvas.width, canvas.height);

                canvas.toBlob((blob) => {
                    const file = new File([blob], "captured_leaf.jpg", { type: "image/jpeg" });
                    const dt = new DataTransfer();
                    dt.items.add(file);
                    imageInput.files = dt.files;
                    displayPreview(file);
                    stopCamera();
                }, "image/jpeg", 0.95);
            });
        }

        if (closeCameraBtn) {
            closeCameraBtn.addEventListener("click", stopCamera);
        }
    }

    function stopCamera() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
        if (cameraModal) cameraModal.style.display = "none";
    }

    // -------------------------------------------------------------
    // 4. Smart Text-to-Speech (TTS) Voice Narration
    // Handles Khmer Voice limitation with graceful English speech fallback & Audio feedback
    // -------------------------------------------------------------
    const ttsBtn = document.getElementById("ttsVoiceBtn");
    let isSpeaking = false;

    // Load available browser voices
    let availableVoices = [];
    function loadVoices() {
        if ("speechSynthesis" in window) {
            availableVoices = window.speechSynthesis.getVoices();
        }
    }
    loadVoices();
    if ("speechSynthesis" in window && speechSynthesis.onvoiceschanged !== undefined) {
        speechSynthesis.onvoiceschanged = loadVoices;
    }

    // Gentle Audio Chime to confirm sound output
    function playChime(success = true) {
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.type = "sine";
            if (success) {
                osc.frequency.setValueAtTime(523.25, ctx.currentTime); // C5
                osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.12); // E5
                gain.gain.setValueAtTime(0.15, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.35);
                osc.start(ctx.currentTime);
                osc.stop(ctx.currentTime + 0.35);
            }
        } catch (e) {
            // AudioContext not allowed before user gesture
        }
    }

    if (ttsBtn) {
        const originalHtml = ttsBtn.innerHTML;

        ttsBtn.addEventListener("click", () => {
            if (isSpeaking) {
                stopSpeech();
                return;
            }

            // Play quick audio chime
            playChime(true);

            const lang = ttsBtn.getAttribute("data-lang") || "km";
            const textKm = ttsBtn.getAttribute("data-text-km") || ttsBtn.getAttribute("data-text") || "";
            const textEn = ttsBtn.getAttribute("data-text-en") || "";
            const audioFile = ttsBtn.getAttribute("data-audio-file");

            // Priority 1: Check if pre-recorded MP3 audio exists in static/audio/
            if (audioFile && lang === "km") {
                const recordedAudio = new Audio(audioFile);
                recordedAudio.play().then(() => {
                    isSpeaking = true;
                    ttsBtn.classList.remove("btn-outline");
                    ttsBtn.classList.add("btn-primary");
                    ttsBtn.innerHTML = "⏹️ កំពុងចាក់សំឡេងពន្យល់... (ចុចដើម្បីឈប់)";

                    recordedAudio.onended = () => {
                        stopSpeech();
                    };
                    return;
                }).catch(() => {
                    // Pre-recorded file not found, fall through to synthesizer
                    proceedWithSynthesis();
                });
                return;
            }

            proceedWithSynthesis();

            function proceedWithSynthesis() {
                if (!("speechSynthesis" in window)) {
                    alert("Text-to-speech is not supported on this browser.");
                    return;
                }

                // Check if system has a Khmer voice
                loadVoices();
                const khmerVoice = availableVoices.find(v => v.lang.toLowerCase().includes("km") || v.name.toLowerCase().includes("khmer"));
                const englishVoice = availableVoices.find(v => v.lang.toLowerCase().startsWith("en")) || availableVoices[0];

                let textToSpeak = "";
                let selectedVoice = null;
                let langCode = "";

                if (lang === "km") {
                    if (khmerVoice) {
                        textToSpeak = textKm;
                        selectedVoice = khmerVoice;
                        langCode = "km-KH";
                    } else {
                        // Fallback: Windows/Chrome has NO native Khmer voice installed.
                        // Read disease name in English so the farmer still hears clear audio guidance!
                        textToSpeak = textEn || textKm;
                        selectedVoice = englishVoice;
                        langCode = "en-US";

                        showAudioToast("ℹ️ កុំព្យូទ័រមិនទាន់មានសំឡេងភាសាខ្មែរទេ (Windows lacks Khmer TTS). កំពុងអានជាភាសាអង់គ្លេសជំនួស... / Speaking in English.");
                    }
                } else {
                    textToSpeak = textEn || textKm;
                    selectedVoice = englishVoice;
                    langCode = "en-US";
                }

                if (!textToSpeak) return;

                window.speechSynthesis.cancel();
                window.speechSynthesis.resume();

                const utterance = new SpeechSynthesisUtterance(textToSpeak.replace(/[\n\r•]+/g, " ").trim());
                utterance.lang = langCode;
                utterance.rate = 0.95;
                if (selectedVoice) {
                    utterance.voice = selectedVoice;
                }

                utterance.onstart = () => {
                    isSpeaking = true;
                    ttsBtn.classList.remove("btn-outline");
                    ttsBtn.classList.add("btn-primary");
                    ttsBtn.innerHTML = "⏹️ " + (lang === "km" ? "កំពុងនិយាយ... (ចុចដើម្បីឈប់)" : "Speaking... (Click to stop)");
                };

                utterance.onend = utterance.onerror = () => {
                    stopSpeech();
                };

                window.speechSynthesis.speak(utterance);
            }
        });

        function stopSpeech() {
            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }
            isSpeaking = false;
            ttsBtn.classList.remove("btn-primary");
            ttsBtn.classList.add("btn-outline");
            ttsBtn.innerHTML = originalHtml;
        }

        function showAudioToast(message) {
            let toast = document.getElementById("audioNoticeToast");
            if (!toast) {
                toast = document.createElement("div");
                toast.id = "audioNoticeToast";
                toast.style.cssText = "position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#1f2937;color:#ffffff;padding:12px 20px;border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,0.3);font-size:0.88rem;z-index:9999;max-width:90%;text-align:center;transition:opacity 0.4s ease;";
                document.body.appendChild(toast);
            }
            toast.textContent = message;
            toast.style.opacity = "1";
            setTimeout(() => {
                toast.style.opacity = "0";
            }, 5500);
        }
    }

    // -------------------------------------------------------------
    // 5. In-Browser Khmer Voice Recorder & MP3 Uploader
    // -------------------------------------------------------------
    const recordAudioBtn = document.getElementById("recordAudioBtn");
    const stopRecordBtn = document.getElementById("stopRecordBtn");
    const audioFileInput = document.getElementById("audioFileInput");
    const audioStatusText = document.getElementById("audioStatusText");
    const existingAudioPlayer = document.getElementById("existingAudioPlayer");
    let recorderInstance = null;
    let recordedChunks = [];

    if (recordAudioBtn && stopRecordBtn) {
        const diseaseId = recordAudioBtn.getAttribute("data-disease-id");
        const audioSrc = `/static/audio/disease_${diseaseId}.mp3`;

        // Check if audio file already exists on server
        fetch(audioSrc, { method: "HEAD" }).then(res => {
            if (res.ok && existingAudioPlayer) {
                existingAudioPlayer.src = audioSrc + "?v=" + Date.now();
                existingAudioPlayer.style.display = "block";
                if (audioStatusText) {
                    audioStatusText.textContent = "✅ មានឯកសារសំឡេងខ្មែរ (Khmer voice active)";
                }
            }
        }).catch(() => {});

        recordAudioBtn.addEventListener("click", async () => {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                recorderInstance = new MediaRecorder(stream);
                recordedChunks = [];

                recorderInstance.ondataavailable = e => {
                    if (e.data.size > 0) recordedChunks.push(e.data);
                };

                recorderInstance.onstop = async () => {
                    const audioBlob = new Blob(recordedChunks, { type: "audio/mp3" });
                    const formData = new FormData();
                    formData.append("audio", audioBlob, `disease_${diseaseId}.mp3`);

                    if (audioStatusText) {
                        audioStatusText.textContent = "⏳ កំពុងរក្សាទុកសំឡេង... (Saving audio...)";
                    }

                    try {
                        const res = await fetch(`/api/upload-audio/${diseaseId}`, {
                            method: "POST",
                            body: formData
                        });
                        const data = await res.json();
                        if (data.success) {
                            if (audioStatusText) {
                                audioStatusText.textContent = "🎉 បានរក្សាទុកជោគជ័យ! (Audio recorded & saved!)";
                            }
                            if (existingAudioPlayer) {
                                existingAudioPlayer.src = data.url + "?t=" + Date.now();
                                existingAudioPlayer.style.display = "block";
                                existingAudioPlayer.play();
                            }
                        }
                    } catch (uploadErr) {
                        alert("មិនអាចរក្សាទុកឯកសារសំឡេងបានឡើយ (Failed to save audio).");
                    }
                    stream.getTracks().forEach(t => t.stop());
                };

                recorderInstance.start();
                recordAudioBtn.style.display = "none";
                stopRecordBtn.style.display = "inline-flex";
                if (audioStatusText) {
                    audioStatusText.textContent = "🎙️ កំពុងថត... សូមនិយាយពន្យល់ពីជំងឺនេះ (Recording...)";
                }
            } catch (micErr) {
                alert("សូមអនុញ្ញាត Microphone នៅក្នុង Browser (Please grant Microphone permission).");
            }
        });

        stopRecordBtn.addEventListener("click", () => {
            if (recorderInstance && recorderInstance.state !== "inactive") {
                recorderInstance.stop();
                stopRecordBtn.style.display = "none";
                recordAudioBtn.style.display = "inline-flex";
            }
        });

        if (audioFileInput) {
            audioFileInput.addEventListener("change", async () => {
                if (audioFileInput.files && audioFileInput.files[0]) {
                    const formData = new FormData();
                    formData.append("audio", audioFileInput.files[0]);

                    if (audioStatusText) {
                        audioStatusText.textContent = "⏳ កំពុងបញ្ចូលឯកសារ... (Uploading MP3...)";
                    }

                    try {
                        const res = await fetch(`/api/upload-audio/${diseaseId}`, {
                            method: "POST",
                            body: formData
                        });
                        const data = await res.json();
                        if (data.success) {
                            if (audioStatusText) {
                                audioStatusText.textContent = "🎉 បានបញ្ចូលឯកសារជោគជ័យ! (MP3 uploaded!)";
                            }
                            if (existingAudioPlayer) {
                                existingAudioPlayer.src = data.url + "?t=" + Date.now();
                                existingAudioPlayer.style.display = "block";
                                existingAudioPlayer.play();
                            }
                        }
                    } catch (uploadErr) {
                        alert("ការបញ្ចូលឯកសារបរាជ័យ (Upload failed).");
                    }
                }
            });
        }
    }

    // -------------------------------------------------------------
    // 6. Interactive Auth Helpers (Password Toggle & Quick Demo Fill)
    // -------------------------------------------------------------
    const togglePasswordBtn = document.getElementById("togglePasswordBtn");
    const passwordInput = document.getElementById("password");

    if (togglePasswordBtn && passwordInput) {
        togglePasswordBtn.addEventListener("click", () => {
            const isPassword = passwordInput.getAttribute("type") === "password";
            passwordInput.setAttribute("type", isPassword ? "text" : "password");
            togglePasswordBtn.textContent = isPassword ? "🙈" : "👁️";
        });
    }

    const fillDemoFarmerBtn = document.getElementById("fillDemoFarmer");
    const fillDemoAdminBtn = document.getElementById("fillDemoAdmin");
    const identifierInput = document.getElementById("identifier");

    if (fillDemoFarmerBtn && identifierInput && passwordInput) {
        fillDemoFarmerBtn.addEventListener("click", () => {
            identifierInput.value = "farmer@ricecare.ai";
            passwordInput.value = "farmer123";
            identifierInput.focus();
        });
    }

    if (fillDemoAdminBtn && identifierInput && passwordInput) {
        fillDemoAdminBtn.addEventListener("click", () => {
            identifierInput.value = "admin@ricecare.ai";
            passwordInput.value = "admin123";
            identifierInput.focus();
        });
    }

    const forgotPasswordLink = document.getElementById("forgotPasswordLink");
    if (forgotPasswordLink) {
        forgotPasswordLink.addEventListener("click", (e) => {
            const isKm = document.documentElement.getAttribute("lang") !== "en";
            alert(isKm
                ? "សូមទាក់ទងអ្នកគ្រប់គ្រងប្រព័ន្ធតាមរយៈអ៊ីមែល (admin@ricecare.ai) ដើម្បីកំណត់ពាក្យសម្ងាត់ឡើងវិញ។"
                : "Please contact the system administrator at admin@ricecare.ai to reset your password.");
        });
    }

    // -------------------------------------------------------------
    // 7. Flash Alerts Auto-dismiss
    // -------------------------------------------------------------
    const alerts = document.querySelectorAll(".alert");
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = "0";
            alert.style.transition = "opacity 0.5s ease";
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });
});
