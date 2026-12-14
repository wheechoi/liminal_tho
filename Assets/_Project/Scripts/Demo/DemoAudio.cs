using Liminal.Audio;
using Liminal.Player;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 데모의 임시 소리 (실행할 때 합성 — 목업의 snd와 같은 소리). 실제 소리 파일이 오면 clip 칸에 넣으면 그걸 쓴다.
    /// 발소리·문 손잡이·초인종·문 쾅·괴물 소리 + 계속 도는 소리 둘(아침 새소리, 머릿속 삐— 소리).
    /// </summary>
    public class DemoAudio : MonoBehaviour
    {
        public AudioClip stepClip, clickClip, bellClip, slamClip, roarClip, beepClip, birdsClip;
        [Range(0f, 1f)] public float masterVolume = 0.8f;

        AudioSource oneShot, beep, birds;
        float beepTarget, birdsTarget;
        const int Rate = MorningAudio.Rate;

        void Awake()
        {
            if (!stepClip) stepClip = MorningAudio.MakeStep();
            if (!clickClip) clickClip = MorningAudio.MakeClick();
            if (!birdsClip) birdsClip = MorningAudio.MakeBirds();
            if (!bellClip) bellClip = MakeBell();
            if (!slamClip) slamClip = MakeSlam();
            if (!roarClip) roarClip = MakeRoar();
            if (!beepClip) beepClip = MakeBeepLoop();
            oneShot = Source(null, false); beep = Source(beepClip, true); birds = Source(birdsClip, true);
            beep.volume = birds.volume = 0; beep.Play(); birds.Play();
        }

        void OnEnable() => GirlAnimator.Footstep += OnFootstep;
        void OnDisable() => GirlAnimator.Footstep -= OnFootstep;

        AudioSource Source(AudioClip c, bool loop)
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.clip = c; s.loop = loop; s.playOnAwake = false; s.spatialBlend = 0;
            return s;
        }

        void Update()
        {
            float k = Mathf.Min(1, Time.deltaTime * 3);
            beep.volume += (beepTarget * 0.3f * masterVolume - beep.volume) * k;       // 삐 소리는 음량 30%로 (목업과 같게)
            birds.volume += (birdsTarget * masterVolume - birds.volume) * k;
        }

        void OnFootstep(bool running) => oneShot.PlayOneShot(stepClip, (running ? 0.5f : 0.32f) * masterVolume);

        /// <summary>문 손잡이 딸깍 + 밀리는 소리.</summary>
        public void Door() { oneShot.PlayOneShot(clickClip, 0.7f * masterVolume); oneShot.PlayOneShot(stepClip, 0.8f * masterVolume); }
        public void Click() => oneShot.PlayOneShot(clickClip, 0.6f * masterVolume);
        public void Bell() => oneShot.PlayOneShot(bellClip, 0.8f * masterVolume);
        public void Slam() => oneShot.PlayOneShot(slamClip, 0.9f * masterVolume);
        public void Roar() => oneShot.PlayOneShot(roarClip, 0.3f * masterVolume);
        /// <summary>머릿속 삐— 소리 (0 = 끔).</summary>
        public void Beep(float v) => beepTarget = v;
        /// <summary>아침 새소리 (0 = 끔).</summary>
        public void Birds(float v) => birdsTarget = v;

        // ---------------- 합성 (목업의 buf.*) ----------------

        static AudioClip MakeBell()   // 초인종 딩동
        {
            var d = new float[(int)(Rate * 1.2f)];
            foreach (var (t, f) in new[] { (0f, 659f), (0.38f, 523f) })
            {
                int s0 = (int)(t * Rate);
                for (int i = 0; i < Rate * 0.7f && s0 + i < d.Length; i++)
                {
                    float u = i / (float)Rate;
                    d[s0 + i] += (Mathf.Sin(2 * Mathf.PI * f * u) + 0.3f * Mathf.Sin(2 * Mathf.PI * f * 2 * u)) * 0.45f * Mathf.Exp(-u * 4);
                }
            }
            return MorningAudio.Clip("DemoBell", d);
        }

        static AudioClip MakeSlam()   // 문 쾅
        {
            var d = new float[(int)(Rate * 0.35f)]; float lp = 0; var rng = new System.Random(7);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)Rate;
                lp += 0.25f * ((float)rng.NextDouble() * 2 - 1 - lp);
                d[i] = lp * 3 * Mathf.Exp(-t * 22) + Mathf.Sin(2 * Mathf.PI * 55 * t) * 0.5f * Mathf.Exp(-t * 12);
            }
            return MorningAudio.Clip("DemoSlam", d);
        }

        static AudioClip MakeRoar()   // 괴물이 나타날 때
        {
            var d = new float[(int)(Rate * 1.1f)]; float lp = 0, ph = 0; var rng = new System.Random(11);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)Rate, u = t / 1.1f;
                lp += 0.12f * ((float)rng.NextDouble() * 2 - 1 - lp);
                ph += 2 * Mathf.PI * (90 - 50 * u) / Rate;
                d[i] = (lp * 2.2f + Mathf.Sign(Mathf.Sin(ph)) * 0.35f * (1 + 0.4f * Mathf.Sin(t * 37))) * Mathf.Sin(Mathf.PI * Mathf.Min(1, u * 1.3f)) * 0.8f;
            }
            return MorningAudio.Clip("DemoRoar", d);
        }

        static AudioClip MakeBeepLoop()   // 0.5초마다 삐
        {
            var d = new float[(int)(Rate * 0.5f)];
            MorningAudio.Beep(d, 0, 3000, 0.2f, 0.07f, 0.5f);
            return MorningAudio.Clip("DemoBeepLoop", d);
        }
    }
}
