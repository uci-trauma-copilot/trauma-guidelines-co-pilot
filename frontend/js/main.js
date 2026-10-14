// const button = document.getElementById("check-backend");
// const status = document.getElementById("backend-status");

// button.addEventListener("click", async () => {
//   button.disabled = true;
//   status.textContent = "Connecting to backend...";
//   try {
//     const response = await fetch("/api/health", {
//       signal: AbortSignal.timeout(5000),
//     });
//     if (!response.ok) throw new Error(`HTTP ${response.status}`);
//     const result = await response.json();
//     if (result.status !== "ok" || result.service !== "backend") {
//       throw new Error("Backend return unexpected message.");
//     }
//     status.textContent = "Success!";
//   } catch (error) {
//     status.textContent = `connection failed: ${error.message}`;
//   } finally {
//     button.disabled = false;
//   }
// });
