import { useState } from 'react';
import { apiUrl } from '../../api/axiosClient';

function avatarSource(value) {
  const path = value?.trim() || '';
  if (path.startsWith('avatars/')) return apiUrl(`/uploads/images/${path}`);
  if (path.startsWith('/uploads/images/')) return apiUrl(path);
  return /^https?:\/\//i.test(path) ? path : '';
}

export default function StudentAvatar({ avatar, name, ...props }) {
  const [failedSrc, setFailedSrc] = useState(null);
  const src = avatarSource(avatar);
  const initials = name?.trim().split(/\s+/).slice(-2).map((word) => word[0]).join('').toUpperCase() || '?';

  return (
    <div {...props}>
      {src && src !== failedSrc
        ? <img className="s-avatar-image" src={src} alt="" onError={() => setFailedSrc(src)} />
        : initials}
    </div>
  );
}
