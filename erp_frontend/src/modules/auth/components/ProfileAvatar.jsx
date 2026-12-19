import { useRef, useState } from "react";
import { Avatar } from "@/shared/components/ui/avatar";
import { Button } from "@/shared/components/ui/button";
import {
  clearStoredAvatar,
  getStoredAvatar,
  getUserInitials,
  readImageAsDataUrl,
  saveStoredAvatar,
} from "@/modules/auth/utils/profileAvatar";

const MAX_AVATAR_BYTES = 2 * 1024 * 1024;

/** Profile photo upload and display. */
export function ProfileAvatar({ user }) {
  const inputRef = useRef(null);
  const [avatarSrc, setAvatarSrc] = useState(() => getStoredAvatar(user?.user_id));
  const [error, setError] = useState(null);

  /** Open file picker for image upload. */
  function handlePickImage() {
    inputRef.current?.click();
  }

  /** Validate and save selected image. */
  async function handleFileChange(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !user?.user_id) return;

    setError(null);
    if (!file.type.startsWith("image/")) {
      setError("Please choose an image file (JPEG, PNG, or WebP).");
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      setError("Image must be 2 MB or smaller.");
      return;
    }

    try {
      const dataUrl = await readImageAsDataUrl(file);
      saveStoredAvatar(user.user_id, dataUrl);
      setAvatarSrc(dataUrl);
    } catch {
      setError("Could not load the image. Try another file.");
    }
  }

  /** Remove saved profile picture. */
  function handleRemove() {
    if (!user?.user_id) return;
    clearStoredAvatar(user.user_id);
    setAvatarSrc(null);
    setError(null);
  }

  const initials = getUserInitials(user);

  return (
    <div className="flex flex-col items-center gap-3">
      <Avatar src={avatarSrc} initials={initials} alt={`${user?.first_name} ${user?.last_name}`} />
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={handleFileChange}
      />
      <div className="flex flex-wrap justify-center gap-2">
        <Button type="button" variant="outline" size="sm" onClick={handlePickImage}>
          Upload photo
        </Button>
        {avatarSrc && (
          <Button type="button" variant="ghost" size="sm" onClick={handleRemove}>
            Remove
          </Button>
        )}
      </div>
      {error && <p className="text-center text-xs text-destructive">{error}</p>}
    </div>
  );
}
