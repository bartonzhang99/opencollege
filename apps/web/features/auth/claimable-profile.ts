import { api } from "@/lib/api";
import { loadProfile, loadProfileId, saveProfileId } from "@/lib/profile-store";

/** The profile made on this device while signed out, which signing in attaches to the account. */
export async function claimableProfileId(): Promise<string | undefined> {
  const profileId = loadProfileId();
  if (profileId) {
    return profileId;
  }
  const localProfile = loadProfile();
  if (!localProfile) {
    return undefined;
  }
  try {
    const saved = await api().saveProfile(localProfile);
    saveProfileId(saved.id);
    return saved.id;
  } catch {
    return undefined;
  }
}
